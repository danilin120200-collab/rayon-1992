"""Offline checks against the uploaded Blueprint source, without simulating UE."""
import math
import operator
import re
import unittest
from pathlib import Path

import prefs_live


def expr(graph, start):
    """Read one expression, beginning at its opening parenthesis."""
    tokens = iter(re.findall(r'"[^"]*"|[()]|[^\s()]+', graph[graph.index(start):]))
    def read():
        result = []
        for tok in tokens:
            if tok == ')':
                return result
            result.append(read() if tok == '(' else tok.strip('`'))
        raise AssertionError('unbalanced expression')
    assert next(tokens) == '('
    return read()


def compute(tree, state):
    if isinstance(tree, str):
        return state[tree] if tree in state else float(tree)
    op, *args = tree
    if op in state:
        return state[op]
    funcs = {'<': operator.lt, '>=': operator.ge, '==': operator.eq,
             '+': operator.add, '*': operator.mul, '/': operator.truediv,
             'or': lambda *xs: any(xs), 'and': lambda *xs: all(xs),
             'KismetMathLibrary.Conv_IntToDouble': float, 'KismetMathLibrary.FFloor': math.floor,
             'KismetMathLibrary.Clamp': lambda x, a, b: max(a, min(x, b)),
             'KismetMathLibrary.SelectInt': lambda x, y, cond: x if cond else y}
    return funcs[op](*(compute(x, state) for x in args))


class LiveSettings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parent / 'live17s' / 'Block16.dsl'
        cls.source = path.read_text('utf-8-sig')
        cls.graph = prefs_live.patch(cls.source)

    def test_fps(self):
        graph = self.graph
        entry = expr(graph, '(if (and (>= (`self.Digit17S`) 0) (< (`self.Number17S`) 100))')
        def enter(text):
            val = -1
            for key in text:
                state = {'self.Digit17S': int(key), 'self.Number17S': val}
                if compute(entry[1], state):
                    val = compute(entry[2][2], state)
            return val
        for fps in range(301):
            self.assertEqual(enter(str(fps)), fps)
        self.assertEqual(enter('301'), 300)
        self.assertEqual(enter('1440'), 144)
        delete = expr(graph, '(set `self.Number17S` (`KismetMathLibrary.SelectInt` -1 ')[2]
        self.assertEqual(compute(delete, {'self.Number17S': 144}), 14)
        self.assertEqual(compute(delete, {'self.Number17S': 7}), -1)
        commit = expr(graph, '(if (or pressClick pressEnter) (if (>= (`self.Number17S`) 0)')
        self.assertFalse(compute(commit[2][1], {'self.Number17S': -1}))
        self.assertTrue(compute(commit[2][1], {'self.Number17S': 0}))
        self.assertEqual(len(commit[2][2:]), 4)
        self.assertEqual(commit[3], ['set', 'self.Type17S', '0'])
        self.assertEqual(graph.count('(set `self.Number17S` -1) (set `self.Type17S` 1)'), 4)
        self.assertIn('`PlayerController.WasInputKeyJustPressed` pc (struct :`KeyName` "NumPad9")', graph)

    def test_cap_priority(self):
        graph = self.graph
        caps = [expr(line, '(bind cap17S')[2] for line in graph.splitlines() if '(bind cap17S' in line]
        self.assertEqual(len(caps), 2)
        for cap in caps:
            for fps in (0, 30, 60, 100, 144, 197, 300):
                for nav, pause, background in ((0,0,0),(1,0,0),(0,1,0),(0,0,1),(1,1,1)):
                    state = {'self.Background17S': background, 'self.NavOpen': nav,
                             'GameplayStatics.IsGamePaused': pause, 'self.P17BackFPS': 15,
                             'self.P17PauseFPS': 60, 'self.P17FPS': fps}
                    self.assertEqual(compute(cap, state), 15 if background else 60 if nav or pause else fps)
        self.assertIn('`GameUserSettings.SetVSyncEnabled` user17S (== (`self.P17VSync`) 1)', graph)
        self.assertEqual(graph.count('"t.MaxFPS "'), 2)
        self.assertIn('`GameUserSettings.SetFrameRateLimit` user17S (`KismetMathLibrary.Conv_IntToDouble` (`self.P17FPS`))', graph)

    def test_timeout(self):
        tick, draw = self.graph.split('(event `self.ReceiveDrawHUD`')
        key = '(if (and (== (`self.MenuPage`) 5) (>= (`GameplayStatics.GetRealTimeSeconds`)'
        for block in (tick, draw):
            guard = expr(block, key)
            for page, t, expected in ((5,14.999,False),(5,15,True),(5,40,True),(1,40,False)):
                self.assertEqual(compute(guard[1], {'self.MenuPage':page, 'self.Timeout17S':15,
                                                     'GameplayStatics.GetRealTimeSeconds':t}), expected)
            self.assertEqual(guard[2], ['set','self.Confirm17S','false'])
        self.assertIn('`GameUserSettings.ApplyResolutionSettings` restoreUser17S', tick)
        self.assertIn('(`KismetMathLibrary.SelectString` "Рабочий стол"', draw)
        self.assertIn('(set `self.Timeout17S` (+ (`GameplayStatics.GetRealTimeSeconds`) 15.0))', draw)
        self.assertNotIn('GameUserSettings.SaveSettings', tick)

    def test_save(self):
        graph = self.graph
        trigger = '(if (`GameplayStatics.SaveGameToSlot` cfg17S "RayonSettings17" 0)'
        block = expr(graph, trigger)
        self.assertLess(graph.index('GameUserSettings.ApplyNonResolutionSettings'), graph.index(trigger))
        self.assertEqual([x[0] for x in block[2:]], ['bind', 'GameUserSettings.ConfirmVideoMode',
                          'GameUserSettings.SaveSettings', 'KismetSystemLibrary.PrintString', 'else'])
        self.assertNotIn('GameUserSettings.SaveSettings', str(block[-1]))
        self.assertLess(graph.index(trigger), graph.index('(bind screenUnit17S'))

    def test_scope(self):
        fields = lambda s: set(re.findall(r'`self\.\w+`',s))
        self.assertEqual(fields(self.source), fields(self.graph))
        for name in ('SaveGameToSlot', 'LoadGameFromSlot', 'DeleteGameInSlot'):
            self.assertEqual(self.graph.count(name), self.source.count(name))
        self.assertEqual(self.graph.count('(')-self.graph.count(')'), self.source.count('(')-self.source.count(')'))
        with self.assertRaises(ValueError):
            prefs_live.patch(self.graph)
        with self.assertRaises(ValueError):
            prefs_live.patch(self.source.replace('17S.Prefs.WriteFailed', 'other'))


if __name__ == '__main__':
    unittest.main()
