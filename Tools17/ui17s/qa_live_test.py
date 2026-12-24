"""Portable tests. No game process or player files are used."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

if __package__:
    from . import qa_live as live
else:
    import qa_live as live


def log(*markers):
    return ''.join(f'LogBlueprintUserMessages: [BP_BlockHUD_C_0] {m}\n'
                   for m in ['Block.Ready', '17S.Prefs.Applied', *markers]) + 'LogExit: Exiting\n'


class LiveQA(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_archive_and_arguments(self):
        base = self.root / 'archive/Windows'
        exe = base / 'Engine/Binaries/Win64/UnrealGame.exe'
        pak = base / 'Rayon1992/Content/Paks/Block.pak'
        for f in (exe, pak):
            f.parent.mkdir(parents=True)
            f.touch()
        self.assertEqual(live.package(self.root), (exe, False))
        args = live.arguments('movie', self.root / 'new folder', False)
        self.assertEqual(args[0], '../../../Rayon1992/Rayon1992.uproject')
        self.assertIn('-RayonAtlas17S', args)
        self.assertIn('-RayonAtlasMovie17S', args)
        self.assertIn('-UserDir="', live.qa.windows_args(args))
        self.assertNotIn('-unattended', args)
        (base / 'Rayon1992/Saved/SaveGames').mkdir(parents=True)
        with self.assertRaises(ValueError):
            live.package(base)

    def test_atlas_proof(self):
        shots = [f'17S.Atlas.Shot.{x}' for x in live.FRAMES['atlas']]
        text = log('World15.Visible', '17S.Atlas.Route.PASS', '17S.Atlas.Center', '17S.Atlas.Zoom',
                   '17S.Atlas.Drag', *shots, '17S.Atlas.Done')
        files = [str(n) for n in range(11)]
        self.assertFalse(live.diagnostics(text, 'atlas', files)['errors'])
        for bad in (text.replace('PASS', 'FAIL'), text.replace(shots[1], shots[0]),
                    text.replace('17S.Atlas.Done', 'other') + 'Command Line: 17S.Atlas.Done'):
            self.assertTrue(live.diagnostics(bad, 'atlas', files)['errors'])
        self.assertTrue(live.diagnostics(text, 'atlas', files[:-1])['errors'])

    def test_missing_log_and_dialog_timeout(self):
        def blocked(exe, args, path, timeout, dialogs):
            dialogs.append('Driver warning')
            raise TimeoutError('No exit')
        with patch.object(live.qa, 'run_game', blocked):
            result = live.probe(Path('dummy'), False, 'bench', self.root / 'run', 5)
        self.assertTrue(result['timed_out'])
        self.assertFalse(result['ok'])
        self.assertEqual(result['dialogs'], ['Driver warning'])
        self.assertIn('Missing or empty runtime log', result['errors'])

    def test_save_is_copied_and_real_screenshot_names(self):
        save = self.root / 'RayonSlot2.sav'
        save.write_bytes(b'original')
        folder = self.root / 'bench-1'
        def run(exe, args, path, timeout, dialogs):
            self.assertIn('-RayonContinue', args)
            self.assertIn('-RayonSlot2', args)
            saved = folder / 'profile/Saved/SaveGames'
            (saved / save.name).write_bytes(b'copy')
            (saved / 'UI17Ready.sav').touch()
            path.write_text(log('Slot14.Restored.2', 'World15.Visible', 'Test.Complete')
                            + 'LogRHI: Warning: driver issue\n', encoding='utf8')
            return 3.2, 0
        with patch.object(live.qa, 'run_game', run):
            data = live.probe(Path('dummy'), False, 'bench', folder, 5, save)
            with self.assertRaises(FileExistsError):
                live.probe(Path('dummy'), False, 'bench', folder, 5, save)
        self.assertTrue(data['ok'], data['errors'])
        self.assertTrue(data['review_warnings'])
        self.assertEqual(save.read_bytes(), b'original')
        shots = folder / 'profile/Saved/Screenshots/Windows'
        shots.mkdir(parents=True)
        (shots / 'bad.png').write_bytes(b'x' * 150)
        name = shots / 'ScreenShot00042.png'
        name.write_bytes(b'\x89PNG\r\n\x1a\n' + b'x' * 150 + b'\0\0\0\0IEND\xaeB`\x82')
        self.assertEqual(live.screenshots(folder), [str(name.relative_to(self.root))])

    def test_restored_after_world_is_failure(self):
        text = log('World15.Visible', 'Slot14.Restored.2', 'Test.Complete')
        self.assertTrue(live.diagnostics(text, 'bench', [], 2)['errors'])

    def test_flow(self):
        text = log('World15.Visible', 'Nav.Open', 'Slot14.Saved.RayonSlot1',
                   'Nav.TimeFrozen', 'Nav.Resume', 'Slot14.Restored.1',
                   'World15.Visible', 'Nav.Open', 'Nav.ExplicitQuit')
        shots = [str(x) for x in range(8)]
        self.assertFalse(live.diagnostics(text, 'flow', shots)['errors'])
        for bad in (text.replace('Restored.1', 'Restored.2'), text.replace('TimeFrozen', 'PauseDrift'),
                    text.replace('Nav.ExplicitQuit', '17S.Flow.Timeout')):
            self.assertTrue(live.diagnostics(bad, 'flow', shots)['errors'])


if __name__ == '__main__':
    unittest.main()
