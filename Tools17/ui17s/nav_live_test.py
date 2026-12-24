"""Run against the 17S source, e.g. RAYON_17S_DSL=... python -B nav_live_test.py."""
import math
import os
from pathlib import Path
import re
import unittest

if __package__:
    from . import nav_live, nav_test
else:
    import nav_live, nav_test


def _fixture():
    default = Path(__file__).resolve().parent / 'live17s' / 'Block16.dsl'
    return Path(os.getenv('RAYON_17S_DSL', default)).read_text('utf-8-sig')


def _expression(line):
    """Read the first assignment on a line ending with optional outer guards."""
    excess = line.count(')') - line.count('(')
    return nav_test.parse(line[:len(line) - excess])[0][2]


def _route(source):
    a, b = source.index('(bind guideFrom '), source.index('(if visiblePOI0')
    # Remove closing parens of the outer WayOn / arrival / else guards.
    return nav_test.parse(source[a:b].rstrip()[:-3] +
                          '(bind route17sCM (`self.AtlasDistance17S`))')


def _eval(expr, env):
    if isinstance(expr, str):
        return env[expr]
    if not isinstance(expr, list):
        return expr
    if expr[0].startswith('self.'):
        return env[expr[0]]
    if expr[0] == 'not':
        return not _eval(expr[1], env)
    return nav_test.OPS[expr[0]](*(_eval(x, env) for x in expr[1:]))


class LiveAtlas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hud = _fixture()
        cls.patched = nav_live.patch(cls.hud)
        cls.code = _route(cls.patched)

    # Reuse the independent C++17 graph comparison and viewport assertions,
    # running the actual 17S distance fields instead of the 17R expressions.
    test_graph = nav_test.Navigation.test_graph
    test_clipping = nav_test.Navigation.test_clipping

    def test_patch(self):
        self.assertEqual(self.patched, nav_live.patch(self.patched))
        for pattern in (r'`self\.[^\x60]+`', r'"/Game/[^"]+"', r':`KeyName` "[^"]+"'):
            self.assertEqual(set(re.findall(pattern, self.hud)),
                             set(re.findall(pattern, self.patched)))
        for original, changed in [('(bind FromNear1 ', '(bind FromNear0 '),
                                  ('(bind pinDiv17S ', '(bind pinDiv17S_BROKEN '),
                                  ('(bind direct17sHi ', '(bind direct17sBad ')]:
            with self.assertRaises(ValueError):
                nav_live.patch(self.patched.replace(original, changed, 1))

    def test_map_distance_independent_of_viewport(self):
        for a,b in [((-14443,1711),(27200,3680)), ((900,-744),(-12242,3620)),
                    ((12900,1600),(15200,1120)), ((7000,1125),(7800,3680))]:
            ref, _ = nav_test.run(self.code,a,b)
            for x,y,z in [(5800,1600,1.0), (0,0,4.5), (*a,None)]:
                w,h,k = (486,174,0.0208*z) if z else (98,78,0.032)
                bounds = (x-w/k,x+w/k,y-h/k,y+h/k)
                cm, lines = nav_test.run(self.code,a,b,bounds)
                self.assertAlmostEqual(cm,ref)
                for line in lines:
                    for east,south in line:
                        self.assertLessEqual(abs(east-x)*k,w+1e-6)
                        self.assertLessEqual(abs(south-y)*k,h+1e-6)

    def test_marker_direction(self):
        for name in ('pin','car'):
            line = next(s for s in self.patched.splitlines() if f'(bind {name}Div17S ' in s)
            divisor = nav_test.parse(line)[0][2]
            for u, v in [(5000,350), (-400,1000), (0,0), (12,2), (0,-340)]:
                env = {'atlasClipX17S':91.86, 'atlasClipY17S':71.86,
                       name+'U17S':u, name+'V17S':v}
                d = _eval(divisor,env)
                self.assertGreaterEqual(d,1)
                self.assertAlmostEqual(max(abs(u/d)/91.86,abs(v/d)/71.86),
                                       min(1,max(abs(u)/91.86,abs(v)/71.86)))
                self.assertAlmostEqual((u/d)*v,(v/d)*u)

    def test_drag_release(self):
        line = next(s for s in self.patched.splitlines() if '(* du17S du17S)' in s)
        condition = nav_test.parse(line+')')[0][1]
        for distance,valid,expected in [(5,True,True),(4,True,False),(8,False,False)]:
            env = {'du17S':distance, 'dv17S':0, 'atlasValid17S':valid,
                   'atlasHeld17S':False, 'self.AtlasMoved17S':False}
            self.assertEqual(_eval(condition,env),expected)

    def test_zoom_anchor_and_drag(self):
        code = self.patched.splitlines()
        delta = next(i for i,s in enumerate(code) if '(bind deltaZoom17S ' in s)
        pan = next(i for i,s in enumerate(code) if '(/ du17S ' in s)
        for z,goal in [(1.0,1.2),(1.2,1.23),(2.7,1.5),(4.5,4.2)]:
            env = {'self.AtlasZoom17S':z,'nextScale17S':goal}
            env['deltaZoom17S'] = _eval(nav_test.parse(code[delta])[0][2],env)
            for i,(axis,uv,offset) in enumerate([('X','U',154),('Y','V',27)]):
                env.update({'self.AtlasAnchor'+uv+'17S':offset, 'self.Atlas'+axis+'17S':1600,
                            'self.AtlasStart'+axis+'17S':1600,'d'+uv.lower()+'17S':offset})
                center = _eval(_expression(code[delta+1+i]),env)
                self.assertTrue(math.isclose(center + offset/(0.0208*goal),
                                             1600 + offset/(0.0208*z)))
                drag = _eval(_expression(code[pan+i]),env)
                self.assertAlmostEqual((1600-drag)*0.0208*z,offset)


if __name__ == '__main__':
    unittest.main()
