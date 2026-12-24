"""Filesystem tests for the staging pipeline. These never start UE or a game."""
import argparse
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

if __package__:
    from . import build
else:
    import build

REAL = Path(__file__).resolve().parents[2] / 'Rayon1992'


class Staging(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='Район 17S ')
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.source = base / 'Исходник'
        self.out = base / 'Build 01'
        self.tools = base / 'Tools'
        self.engine = base / 'Epic Games/UE_5.9/Engine'
        self.music = base / 'Menu.wav'
        self.project = self.out / build.PROJECT
        self.source.mkdir()
        shutil.copyfile(REAL / build.DESCRIPTOR, self.source / build.DESCRIPTOR)
        shutil.copytree(REAL / 'Config', self.source / 'Config')
        shutil.copytree(REAL / 'SourceArt', self.source / 'SourceArt')
        self.slot = self.source / 'Saved/SaveGames/RayonSlot3.sav'
        self.slot.parent.mkdir(parents=True)
        self.slot.write_bytes(b'local slot')
        for rel in build.ASSETS:
            asset = self.source / 'Content' / rel
            asset.parent.mkdir(parents=True, exist_ok=True)
            asset.write_bytes(bytes.fromhex('c1832a9e'))
        for rel in ('editor.py', 'nav17.h', 'runtime/Rayon1992.Build.cs', 'runtime/Rayon1992.Target.cs',
                    'runtime/Rayon1992Editor.Target.cs', 'runtime/RayonGameInstance.h',
                    'runtime/RayonGameInstance.cpp', 'art/Yard.png', 'art/Garages.png', 'art/Ring.png'):
            path = self.tools / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        self.music.write_bytes(b'RIFF' + b'\x00' * 4 + b'WAVE')
        for rel in ('Build/BatchFiles/Build.bat', 'Build/BatchFiles/RunUAT.bat',
                    'Binaries/Win64/UnrealEditor-Cmd.exe', 'Binaries/Win64/UnrealPak.exe'):
            path = self.engine / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()

    def test_project_and_settings(self):
        original = {p: build.sha(p) for p in self.source.rglob('*') if p.is_file()}
        build.check_inputs(self.source, self.engine, self.music, self.tools)
        self.out.mkdir()
        build.copy_source(self.source, self.project, self.tools)
        self.assertEqual(original, {p: build.sha(p) for p in self.source.rglob('*') if p.is_file()})
        self.assertFalse((self.project / 'Saved').exists())
        self.assertEqual(self.slot.read_bytes(), b'local slot')
        doc = json.loads(build.read(self.project / build.DESCRIPTOR))
        self.assertEqual(doc['Modules'][0]['Name'], 'Rayon1992')
        enabled = {p['Name'] for p in doc['Plugins'] if p['Enabled']}
        self.assertTrue({'EnhancedInput', 'CommonUI', 'BlueprintToolsets'} <= enabled)
        files = [p.relative_to(self.project).as_posix() for p in self.project.rglob('*') if p.is_file()]
        for rel in ('Source/Rayon1992.Target.cs', 'Source/Rayon1992Editor.Target.cs',
                    'Source/Rayon1992/Rayon1992.Build.cs', 'Source/Rayon1992/RayonGameInstance.cpp',
                    'Source/Rayon1992/RayonGameInstance.h', 'Source/Rayon1992/nav17.h'):
            self.assertIn(rel, files)
        engine = build.read(self.project / 'Config/DefaultEngine.ini')
        for key in build.UNPIN:
            self.assertNotIn(key + '=', engine)
        for setting in ('GameDefaultMap=/Engine/Maps/Entry', 'EditorStartupMap=/Game/Street/Block',
                        'GameInstanceClass=/Script/Rayon1992.RayonGameInstance',
                        'GameViewportClientClassName=/Script/CommonUI.CommonGameViewportClient',
                        'r.Streaming.PoolSize=1500'):
            self.assertIn(setting, engine)
        game = build.read(self.project / 'Config/DefaultGame.ini')
        self.assertEqual(game.count('+MapsToCook='), 2)
        self.assertIn('+DirectoriesToAlwaysCook=(Path="/Game/UI17S")', game)
        self.assertIn('ProjectID=', game)

    def test_ini_sections_preserve_repeated_ue_entries(self):
        sample = '[Other]\nr.VSync=1\n[SystemSettings]\nR.vSyNc = 1\n+X=1\n+X=2\n'
        updated = build._ini(sample, 'systemsettings', remove=build.UNPIN, add=('+X=2', '+X=3'))
        self.assertEqual(updated, '[Other]\nr.VSync=1\n[SystemSettings]\n+X=1\n+X=2\n+X=3\n')

    def test_missing_and_modified_inputs(self):
        asset = self.source / 'Content' / build.ASSETS[0]
        asset.write_bytes(b'version https://git-lfs.github.com/spec/v1')
        with self.assertRaisesRegex(ValueError, 'Unmaterialized'):
            build.check_inputs(self.source, self.engine, self.music, self.tools)
        build.write(self.source / 'SourceArt/Block16.dsl', 'unpublished UI')
        with self.assertRaisesRegex(ValueError, 'differs from 17R'):
            build.check_inputs(self.source, self.engine, self.music, self.tools)
        self.assertFalse(self.out.exists())

    def test_output_is_new_and_separate(self):
        args = argparse.Namespace(source=self.source / build.DESCRIPTOR, output=self.out, engine=self.engine.parent)
        self.assertEqual(build.layout(args), (self.source.resolve(), self.engine.resolve(), self.out.resolve()))
        for candidate in (self.source, self.source / 'out', self.engine / 'out', self.out.parent):
            args.output = candidate
            with self.assertRaises(ValueError):
                build.layout(args)

    def test_plan_and_import_contract(self):
        argv = ['build.py', '--source', self.source, '--engine', self.engine, '--output', self.out,
                '--music', self.music, '--plan', '--profile', 'qa', '--index']
        result = io.StringIO()
        with mock.patch.object(sys, 'argv', list(map(str, argv))), contextlib.redirect_stdout(result):
            build.main()
        self.assertFalse(self.out.exists())
        plan = json.loads(result.getvalue())
        self.assertEqual([x[0] for x in plan['commands']], ['compile', 'import', 'cook'])
        self.assertIn('-run=pythonscript', plan['commands'][1][1])
        self.assertIn('BuildCookRun', plan['commands'][2][1])
        self.assertEqual(plan['profile'], 'qa')
        self.assertTrue(plan['index'])
        self.project.mkdir(parents=True)
        report = self.project / 'ui17s.checked.json'
        for status in (False, 1, 'true', None):
            build.write(report, json.dumps({'verified': status, 'profile': 'player'}))
            with self.assertRaises(ValueError):
                build.checked(self.project, 'player')
        build.write(report, '{"verified":true,"profile":"qa"}')
        with self.assertRaises(ValueError):
            build.checked(self.project, 'player')
        self.assertTrue(build.checked(self.project, 'qa')['verified'])

    def test_preserve_paths_with_spaces_and_cyrillic(self):
        self.out.mkdir()
        steps = build.commands(self.engine, self.out, self.tools)
        with mock.patch.dict(os.environ, {'SystemRoot': 'C:/Windows'}), \
                mock.patch.object(build.subprocess, 'run', return_value=mock.Mock(returncode=0)) as run:
            build._invoke(*steps[0], self.out, {})
            self.assertIn('-Project="%R17_ARG3%"', build.read(self.out / 'compile.cmd'))
            self.assertEqual(run.call_args.kwargs['env']['R17_ARG3'], str(self.project / build.DESCRIPTOR))
            build._invoke(*steps[1], self.out, {})
            self.assertIn('-script="' + str(self.tools / 'editor.py') + '"', run.call_args.args[0])

    def test_partial_lfs_checkout_fails_before_build(self):
        self.out.mkdir()
        pointer = self.source / 'Content/SomeActor.uasset'
        pointer.write_bytes(b'version https://git-lfs.github.com/spec/v1\n')
        with self.assertRaisesRegex(ValueError, 'Git LFS object missing'):
            build.copy_source(self.source, self.project, self.tools)
        self.assertTrue(pointer.is_file())

    def test_pak_contents_and_optional_index(self):
        pak = self.out / 'Rayon1992/Content/Paks/Window.pak'
        pak.parent.mkdir(parents=True)
        pak.touch()
        files = ['Engine/Content/Maps/Entry.umap']
        files.extend('Rayon1992/Content/' + name for name in build.ASSETS)
        files.extend('Rayon1992/Content/UI17S/' + name + '.uasset' for name in
                     ('Yard', 'Garages', 'Ring', 'Menu', 'MX_Menu', 'SC_Music',
                      'SC_Radio', 'SC_Speech', 'SC_Fx', 'SC_Ambient'))

        def list_assets(name, cmd, out, env):
            self.assertIn('-List', cmd)
            build.write(out / (name + '.log'), '\n'.join(files))

        with mock.patch.object(build, '_invoke', side_effect=list_assets):
            build.verify_paks(self.out, self.engine, self.out, {})
            indexed = {'RAYON17S_INDEX': '1'}
            with self.assertRaisesRegex(ValueError, 'bp_blockindex17s'):
                build.verify_paks(self.out, self.engine, self.out, indexed)
            files.append('Rayon1992/Content/Logic/BP_BlockIndex17S.uasset')
            build.verify_paks(self.out, self.engine, self.out, indexed)
            files.remove('Rayon1992/Content/UI17S/Garages.uasset')
            with self.assertRaisesRegex(ValueError, 'garages.uasset'):
                build.verify_paks(self.out, self.engine, self.out, indexed)

    def test_archive_has_complete_native_layout_no_user_data(self):
        game = self.out / 'archive/Windows'
        names = ('Rayon1992.exe', 'Rayon1992/Binaries/Win64/Rayon1992.exe',
                 'Rayon1992/Content/Paks/Rayon1992-Windows.pak', 'Engine/Binaries/Win64/example.dll')
        for rel in (*names, 'Rayon1992/Saved/SaveGames/RayonSlot0.sav',
                    'Rayon1992/Saved/Logs/Rayon1992.log', 'backup.sav'):
            item = game / rel
            item.parent.mkdir(parents=True, exist_ok=True)
            item.write_bytes(b'fixture')
        self.assertEqual(build.stage_root(self.out), game)
        file = build.archive(game, self.out)
        with zipfile.ZipFile(file) as data:
            self.assertIsNone(data.testzip())
            self.assertEqual(set(data.namelist()), {build.PREFIX + name for name in names} |
                             {build.PREFIX + 'Rayon1992/Saved/SaveGames/'})
        with self.assertRaises(ValueError):
            build.archive(game, self.out)


if __name__ == '__main__':
    unittest.main()
