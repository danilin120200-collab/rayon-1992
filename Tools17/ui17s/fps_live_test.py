"""Portable graph and log-fixture tests. These never start a game."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

if __package__:
    from . import fps_live as fps, boot_live, prefs_live, startup
else:
    import fps_live as fps
    import boot_live
    import prefs_live
    import startup


def log(cap=100, sync=0):
    events = [f'17S.FPS.Request.{cap}.{sync}', 'Block.Ready', '17S.Prefs.Applied',
              'World15.Visible', f'17S.FPS.Start.Max.{cap}.0', f'17S.FPS.Start.Sync.{sync}',
              'Test.Gas', f'17S.FPS.Drive.Max.{cap}.0', f'17S.FPS.Drive.Sync.{sync}',
              'Test.End', f'17S.FPS.Stop.Max.{cap}.0', f'17S.FPS.Stop.Sync.{sync}', 'Test.Complete']
    return ''.join(f'LogBlueprintUserMessages: [BP_BlockHUD_C_0] {m}\n'
                   for m in events) + 'LogExit: Exiting\n'


def csv_text(rate, count=None):
    return 'GPUTime,FrameTime\n' + f'4,{1000/rate}\n' * (count or rate * 8) + 'GPUTime,FrameTime\n[metadata]\n'


def data(text):
    return fps.qa_live.diagnostics(text, 'bench', [])


class FPSMatrix(unittest.TestCase):
    def test_graph(self):
        path = Path(__file__).resolve().parent / 'live17s' / 'Block16.dsl'
        source = path.read_text('utf-8-sig')
        patched = prefs_live.patch(boot_live.transform(source, 'qa'))
        result = fps.instrument(patched)
        startup.begin_play(result)
        split = '(event `self.ReceiveTick`'
        self.assertEqual(patched.split(split)[1], result.split(split)[1])
        self.assertNotIn('RayonFPS17S', boot_live.transform(source, 'player'))
        self.assertLess(result.index('17S.Prefs.Restored'), result.index('17S.FPS.Request.'))
        self.assertLess(result.index('17S.FPS.Request.'), result.index('(set `self.Apply17S` true)'))
        for token in ('SaveGameToSlot', 'LoadGameFromSlot', 'ExecuteConsoleCommand',
                      'SaveSettings', 'DeleteGameInSlot', 'KismetSystemLibrary.Delay'):
            self.assertEqual(result.count(token), patched.count(token))
        self.assertEqual(result.count('GetConsoleVariableFloatValue` "t.MaxFPS"'), 3)
        self.assertEqual(result.count('GetConsoleVariableIntValue` "r.VSync"'), 3)
        for _, (cap, sync) in fps.CASES:
            self.assertIn(f'(set `self.P17FPS` {cap}) (set `self.P17VSync` {sync})', result)
        with self.assertRaises(ValueError):
            fps.instrument(result)
        with self.assertRaises(ValueError):
            fps.instrument(patched.replace('"Test.Gas"', '"other"'))

    def test_matrix(self):
        self.assertEqual({pair for _, pair in fps.CASES},
                         {(cap, sync) for cap in (0, 30, 60, 100, 144) for sync in (0, 1)})
        for _, (cap, sync) in fps.CASES:
            args = fps.arguments(Path('test folder'), False, cap, sync)
            self.assertIn('-RayonBench', args)
            self.assertIn(f'-RayonFPS17S{cap}V{sync}', args)
            self.assertIn('-UserDir=' + str(Path('test folder') / 'profile'), args)
            self.assertFalse(any(arg.lower().startswith(('-execcmds', '-benchmark', '-fps=',
                                                          '-usefixedtimestep', '-forcelogflush')) for arg in args))
            run = data(log(cap, sync))
            fps.assess(run, cap, sync, csv_text(cap or 200))
            self.assertFalse(run['errors'])
            self.assertEqual(run['cap_result'], 'near_target' if cap else 'baseline')
        with self.assertRaises(ValueError):
            fps.arguments(Path('output'), True, 500, 0)

    def test_readback_and_event_order(self):
        for text in (log().replace('Drive.Sync.0', 'Drive.Sync.1'),
                     log().replace('Start.Max.100.0', 'Start.Max.0'),
                     log().replace('Test.Gas', 'Test.Stop'),
                     log().replace('17S.Prefs.Applied', 'other'),
                     log().replace('Request.100.0', 'Request.144.0'),
                     log().replace('17S.FPS.Stop', 'other') + 'Command Line: t.MaxFPS = 100 r.VSync = 0',
                     'Command Line: -UseFixedTimeStep\n' + log()):
            with self.assertRaises(ValueError):
                fps.assess(data(text), 100, 0, csv_text(100))

    def test_cap_violations_and_insufficient_evidence(self):
        for capture in (csv_text(150), csv_text(100, 20), csv_text(100) + 'partial',
                        csv_text(100).replace('[metadata]', '[metadata] -fps=100')):
            with self.assertRaises(ValueError):
                fps.assess(data(log()), 100, 0, capture)
        for rate, baseline_rate, expected in ((100, 200, 'near_target'), (100, 101, 'insufficient_headroom'),
                                              (60, 60, 'below_target_inconclusive')):
            run = dict(data(log()), target=100)
            fps.assess(run, 100, 0, csv_text(rate))
            baseline = dict(data(log(0)), target=0)
            fps.assess(baseline, 0, 0, csv_text(baseline_rate))
            self.assertEqual(fps.verdict(run, baseline), expected)
            self.assertEqual(fps.verdict(run, None), 'missing_baseline')

    def test_disposable_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            def run(exe, args, path, timeout, dialogs):
                saved = path.parent / 'profile/Saved'
                folder = saved / 'Profiling/CSV'
                folder.mkdir(parents=True)
                (saved / 'SaveGames').mkdir()
                (saved / 'SaveGames/UI17Ready.sav').touch()
                if path.parent.name == 'unexpected':
                    (saved / 'SaveGames/RayonSettings17.sav').touch()
                (folder / 'capture.csv').write_text(csv_text(100), encoding='utf8')
                text = log()
                if path.parent.name == 'loaded':
                    text = text.replace('Block.Ready', '17S.Prefs.Restored')
                path.write_text(text, encoding='utf8')
                return None, 0

            with patch.object(fps.qa, 'run_game', run), patch.object(fps.qa, 'avoid_overlap'):
                root = Path(tmp)
                good = fps.probe(Path('dummy'), False, root / 'clean', 100, 0, 2)
                self.assertFalse(good['errors'])
                self.assertEqual(good['frames']['fps'], 100)
                with self.assertRaises(FileExistsError):
                    fps.probe(Path('dummy'), False, root / 'clean', 100, 0, 2)
                bad = fps.probe(Path('dummy'), False, root / 'unexpected', 100, 0, 2)
                self.assertTrue(bad['errors'])
                self.assertFalse(bad['isolated'])
                loaded = fps.probe(Path('dummy'), False, root / 'loaded', 100, 0, 2)
                self.assertFalse(loaded['isolated'])


if __name__ == '__main__':
    unittest.main()
