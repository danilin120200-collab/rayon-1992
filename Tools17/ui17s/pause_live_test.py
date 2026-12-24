"""Exercise the actual generated predicates and volume curve outside UE."""
from pathlib import Path
import math
import operator
import unittest
from prefs_live_test import expr
import pause_live
import startup

SRC = Path(__file__).parent / 'live17s' / 'Block16.dsl'


def evaluate(node, values):
    if isinstance(node, str):
        if node in values:
            return values[node]
        return float(node)
    op, *args = node
    if op in values:
        return values[op]
    f = {'and': lambda *a: all(a), 'or': lambda *a: any(a), 'not': operator.not_,
         '>=': operator.ge, '>': operator.gt, '<': operator.lt, '==': operator.eq,
         '-': operator.sub, '/': operator.truediv,
         'KismetMathLibrary.FClamp': lambda x, a, b: max(a, min(x, b)),
         'KismetMathLibrary.SelectFloat': lambda a, b, test: a if test else b}
    return f[op](*(evaluate(x, values) for x in args))


class Pause(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = SRC.read_text('utf-8-sig')
        cls.graph = pause_live.patch(cls.src)
        cls.tick, cls.draw = cls.graph.split(pause_live.DRAW)

    def test_scopes_and_input_ownership(self):
        startup.begin_play(self.graph)
        top = expr(self.draw, '(if (== (`self.MenuPage`) 4)\n       (if hover17S')
        self.assertEqual(top[-1][0], 'else')
        self.assertIn('self.SlotWrite14', str(top[-1]))
        self.assertNotIn('self.SlotWrite14', str(top[:-1]))
        guard = expr(self.draw, '(if (and (== (`self.MenuTab`) 4) (not (`self.MenuPulse`)))')[1]
        for tab in range(5):
            for back in (False, True):
                self.assertEqual(evaluate(guard, {'self.MenuTab': tab, 'self.MenuPulse': back}),
                                 tab == 4 and not back)

    def test_no_click_seams(self):
        fields = expr(self.draw, '(if hover17S (if (and mouseOK (>= pointerU -43.0)')[2:]
        self.assertEqual(len(fields), 6)
        for half in range(418, 1011):
            y = half / 2
            data = dict(mouseOK=True, pointerU=150, pointerV=y)
            found = [int(f[2][2]) for f in fields if evaluate(f[1], data)]
            self.assertEqual(found, [math.floor((y - 210) / 49)] if 210 <= y < 504 else [])

    def test_radio_deadline(self):
        guard = expr(self.tick, '(if (and (not (`self.NavOpen`)) (not (`GameplayStatics.IsGamePaused`))\n             (`self.MutedFM17S`)')[1]
        self.assertEqual(self.graph.count('(`AudioComponent.SetPaused` (`self.Radio135`) false)'), 1)
        self.assertNotIn('`AudioComponent.SetPaused` (`self.Radio135`) false', self.draw)
        self.assertEqual(self.graph.count('/Game/Sound/Radio135.Radio135'), self.src.count('/Game/Sound/Radio135.Radio135'))
        for playing in [False, True]:
            for paused in [True, False]:
                for opened in [True, False]:
                    for target, clock in [(0, 10), (4.2, 4.19), (4.2, 4.2), (4.2, 10)]:
                        state = {'self.NavOpen': opened, 'GameplayStatics.IsGamePaused': paused,
                                 'self.MutedFM17S': playing, 'self.Unmute17S': target,
                                 'GameplayStatics.GetRealTimeSeconds': clock}
                        self.assertEqual(evaluate(guard, state), playing and not paused and
                                         not opened and 0 < target <= clock)
        release = expr(self.draw, '(if (and (`self.MutedFM17S`) (not (`self.SlotRequest14`))')[1]
        for reload in (True, False):
            self.assertEqual(evaluate(release, {'self.MutedFM17S': True, 'self.SlotRequest14': reload,
                             'KismetSystemLibrary.IsValid': True}), not reload)

    def test_fade_graph(self):
        term = expr(self.tick, '(bind radioFade17S ')[2]
        for delta, gain in [(-0.2, .0001), (0, .0001), (.13, .5), (.26, 1), (.4, 1)]:
            self.assertAlmostEqual(evaluate(term, {'self.Unmute17S': 5.2,
                'GameplayStatics.GetRealTimeSeconds': 5.2 + delta}), gain)
        self.assertEqual(evaluate(term, {'self.Unmute17S': 0, 'GameplayStatics.GetRealTimeSeconds': 0}), 1)

    def test_pause_boundary(self):
        self.assertIn('"UI17Home"', self.draw)
        self.assertEqual(self.draw.count('(`GameplayStatics.DeleteGameInSlot` "UI17Pause" 0)'), 2)
        self.assertIn('`self.NavOpen`)) (not (`GameplayStatics.IsGamePaused`)))\n (bind pc ', self.tick)
        self.assertLess(self.tick.index('"t.MaxFPS "'), self.tick.index('(bind pc (`self.GetOwningPlayerController`))'))
        with self.assertRaises(ValueError):
            pause_live.patch(self.graph)


if __name__ == '__main__':
    unittest.main()
