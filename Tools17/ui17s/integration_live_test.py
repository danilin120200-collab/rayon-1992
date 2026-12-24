"""17S integration tests on fixtures, including failure paths. No Unreal engine."""
from pathlib import Path
import json
import os

import subprocess
import tempfile
import unittest
import zipfile
from unittest.mock import patch

import build_live as driver
import editor_live
import live
import movie_live


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = live.ORIGINAL.read_text('utf-8-sig')
        cls.player = live.prepare(cls.before)
        cls.qa = live.prepare(cls.before, 'qa')

    def test_graph(self):
        for graph in (self.player, self.qa):
            stats = live.summary(graph)
            self.assertEqual((stats['roads'], stats['poi']), (36, 11))
            self.assertEqual(graph.count('`GameplayStatics.OpenLevel`'), 1)
            self.assertEqual(graph.count('`self.NavOpen` true'), 1)
            self.assertIn('`self.Mix135`) radioFade17S', graph)
            self.assertIn('"/Game/Surface/Maps/Garages17S.Garages17S"', graph)
            self.assertEqual(graph.count('`GameUserSettings.SaveSettings`'), 1)
            self.assertIn('`self.P17LobbyFPS`', graph)
            self.assertIn('`GameUserSettings.ApplyResolutionSettings` restoreUser17S', graph)
            editor_live.verify_graph(graph, graph)
            with self.assertRaises(RuntimeError):
                editor_live.verify_graph(graph.replace('SaveGameToSlot', '', 1), graph)
        self.assertNotIn('RayonFPS17S', self.player)
        self.assertEqual(self.qa.count('17S.FPS.Request.'), 10)
        self.assertEqual(self.qa.split('`self.ReceiveTick`')[1], self.player.split('`self.ReceiveTick`')[1])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name) / 'Проект с пробелами'
        self.src, self.out = base / 'lab17/Rayon1992', base / 'новая папка'
        for f in [*(f'Content/{x}' for x in driver.ESSENTIAL), 'Config/DefaultEngine.ini',
                  'SourceArt/YardDriver17.dsl', 'Saved/SaveGames/RayonSlot5.sav',
                  'Plugins/UI/Saved/test.txt', 'Content/Test.asset', 'Intermediate/a', '.git/config',
                  'Content/other.ubulk', 'SourceArt/Block16.dsl', 'Binaries/Game.exe']:
            p = self.src / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b'fixture')
        (self.src / driver.HUD).write_bytes(b'\xef\xbb\xbf' + self.before.replace('\n','\r\n').encode())
        enabled = ['BlueprintToolsets', 'EditorScriptingUtilities', 'PythonScriptPlugin']
        descriptor = {'Plugins':[{'Name':k,'Enabled':True} for k in enabled]}
        (self.src / driver.PROJECT).write_text(json.dumps(descriptor), 'utf8')

    def test_stage(self):
        old = (self.src / driver.HUD).read_bytes()
        plan = driver.stage(self.src, self.out, 'player')
        self.assertEqual(plan['candidate']['sha256'], live.digest(self.player))
        dest = self.out / 'Rayon1992'
        self.assertEqual((dest / driver.HUD).read_text('utf8'), self.player)
        self.assertEqual(old, (self.src / driver.HUD).read_bytes())
        self.assertEqual((dest / 'SourceArt/YardDriver17.dsl').read_bytes(), b'fixture')
        for f in ['Saved', 'Plugins/UI/Saved', '.git', 'Intermediate', 'Binaries']:
            self.assertFalse((dest / f).exists())
        self.assertEqual(driver.source_path(self.src / driver.PROJECT), self.src)
        self.assertEqual(driver.source_path(self.src.parent.parent), self.src)
        with self.assertRaises(ValueError):
            driver.stage(self.src, self.out, 'player')
        with self.assertRaises(ValueError):
            driver.stage(self.src, self.src / 'copy', 'player')

    def test_legacy_or_changed(self):
        with self.assertRaises(ValueError):
            live.prepare(self.qa)
        (self.src / driver.HUD).write_text(self.before + ' ', 'utf8')
        with self.assertRaisesRegex(ValueError, 'changed'):
            driver.stage(self.src, self.out, 'qa')
        self.assertFalse(self.out.exists())

    def test_incomplete(self):
        (self.src / 'Content' / driver.ESSENTIAL[-1]).unlink()
        with self.assertRaisesRegex(ValueError, 'Missing content'):
            driver.stage(self.src, self.out, 'baseline')
        self.assertFalse(self.out.exists())

    def test_lfs_and_reparse(self):
        stub = self.src / 'Content/other.ubulk'
        stub.write_bytes(b'version https://git-lfs.github.com/spec/v1')
        with self.assertRaisesRegex(ValueError, 'LFS'):
            driver.stage(self.src, self.out, 'baseline')
        stub.unlink()
        if os.name == 'posix':
            stub.symlink_to(self.src / 'Saved/SaveGames/RayonSlot5.sav')
            with self.assertRaisesRegex(ValueError, 'link'):
                driver.stage(self.src, self.out, 'baseline')
            self.assertFalse(self.out.exists())

    def test_receipt(self):
        plan = driver.stage(self.src, self.out, 'baseline')
        self.assertEqual(plan['base'], plan['candidate'])
        self.assertEqual((self.out / 'Rayon1992' / driver.HUD).read_text(), self.before)
        with self.assertRaisesRegex(ValueError, 'verified'):
            driver.checked(self.out, plan)
        driver.write_json(self.out / 'imported.json', dict(verified=True, profile='baseline', source=live.BASE))
        log = self.out / 'editor.log'
        log.write_text('LogBlueprint: Error: node lost')
        with self.assertRaisesRegex(ValueError, 'node lost'):
            driver.checked(self.out, plan)
        log.write_text('LogExit: Exiting')
        driver.checked(self.out, plan)

    def test_commands(self):
        edit, uat = driver.commands(self.out / 'UE_5.9/Engine', self.out)
        self.assertIn('-run=pythonscript', edit)
        self.assertIn('-platform=Win64', uat)
        self.assertNotIn('-build', uat)
        self.assertIn('-cook', uat)
        self.assertNotIn(str(self.src), str((edit,uat)))
        self.assertIn('-map=/Game/Street/Block', uat)
        with patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)) as run:
            self.out.mkdir()
            rc = driver.verify_runs(self.out, 'qa', None)
            self.assertEqual(rc, 0)
            self.assertEqual(run.call_count, 8)
            self.assertIn('fps_live.py', str(run.call_args))

    def test_movie_rejects_bad_frames(self):
        bad = self.src / 'Content/Test.asset'
        with self.assertRaises(ValueError):
            movie_live.make_movie([(0., bad), (.1, bad)], self.out / 'movie.mov')

    def test_local_diagnostics(self):
        (self.out / 'timing').mkdir(parents=True)
        driver.write_json(self.out / 'plan.json', dict(profile='player'))
        data = {str(i):dict(ok=True, visible_s=seconds, warnings=[], args=['secret'], screens=['one'])
                for i, seconds in enumerate([8, 3, 5])}
        driver.write_json(self.out / 'timing/results.json', dict(runs=data))
        (self.out / 'editor.log').write_text('Log: Warning: mask ' + str(self.out) + ' token=secret\n', 'utf8')
        (self.out / 'RayonSlot1.sav').write_bytes(b'secret')
        driver.report_live.produce(self.out)
        with zipfile.ZipFile(self.out / 'Report_17S.zip') as z:
            self.assertNotIn('RayonSlot1.sav', z.namelist())
            text = b''.join(z.read(name) for name in z.namelist())
            self.assertNotIn(b'secret', text)
            self.assertNotIn(str(self.out).encode(), text)
            times = json.loads(z.read('summary.json'))['cases']['timing']
            self.assertEqual((times['first_s'], times['repeat_median_s']), (8, 4))


if __name__ == '__main__':
    unittest.main()
