"""BP_BlockHUD, ReceiveDrawHUD. One set of world-space road fractions for both maps.

patch(hud) is pure. A different road graph or unknown drawing protocol is a
merge conflict, never a request to restore an older HUD. No new BP fields.
"""
import hashlib
import math
import re


_ROADS = re.compile(r'\(bind FromNear(\d+) \(`KismetMathLibrary.FindClosestPointOnSegment` '
                    r'guideFrom \(([-.\d]+) ([-.\d]+) 0.0\) \(([-.\d]+) ([-.\d]+) 0.0\)\)\)')
_FRACTIONS = re.compile(r'\(bind tA(\d+) [^\n]+?(?=\(bind loRoad\1 )')
# Only the two snap calculations and the 72 interpolation parameters.
_GRAPH = 'ba10a2eedeac29f4c204a81c37eb6bbee3b45107a41060fc9967a4dda97e9488'
_ARC = '(bind longArc (> (`KismetMathLibrary.Abs` (- (`self.FromArc`) (`self.ToArc`))) 8755.0))'


def roads(hud):
    """Segment number -> ((east, south), (east, south)), centimetres."""
    return {int(i): ((float(a), float(b)), (float(c), float(d)))
            for i, a, b, c, d in _ROADS.findall(hud)}


def _require(ok, reason):
    if not ok:
        raise ValueError('Navigation: ' + reason)


def _one(text, needle, replacement):
    _require(text.count(needle) == 1, 'expected a single ' + needle[:52])
    return text.replace(needle, replacement)


def _sum(terms):
    if len(terms) == 1:
        return terms[0]
    n = len(terms) // 2
    return f'(+ {_sum(terms[:n])} {_sum(terms[n:])})'


def _length(segments):
    # The four sides of the rectangular ring have two alternatives. This
    # follows longArc, including the partial side at each end of the route.
    length = sum(math.dist(*segments[i]) for i in range(28, 32))
    terms = ['(`KismetMathLibrary.Vector_Distance` pathFrom (`self.FromRoad`))',
             '(`KismetMathLibrary.Vector_Distance` pathTo (`self.ToRoad`))',
             f'(`KismetMathLibrary.SelectFloat` (- {length} ring17sCM) ring17sCM longArc)']
    for i, (a, b) in segments.items():
        if not 28 <= i <= 31:
            terms.append(f'(* {math.dist(a,b):.6f} (`KismetMathLibrary.Abs` (- tA{i} tB{i})))')
    return ('(bind ring17sCM (`KismetMathLibrary.Abs` (- (`self.FromArc`) (`self.ToArc`))))\n'
            f'(bind route17sCM (`KismetMathLibrary.SelectFloat` wayDistance {_sum(terms)} '
            '(< wayDistance 450.0)))')


def _clip_road(body, i, start, end):
    # Clip the parameter interval, never the two coordinates separately.
    # This leaves the original material, line weight, pan and zoom untouched.
    for name, low, op, merge in (('lo', True, 'FMin', 'FMax'), ('hi', False, 'FMax', 'FMin')):
        limits = []
        for axis, a, b in zip('XY', start, end):
            bound = 'min' if (b > a) == low else 'max'
            limits.append(f'(/ (- {bound}{axis} {a}) {b-a})')
        old = f'(bind {name}Road{i} (`KismetMathLibrary.{op}` tA{i} tB{i}))'
        new = (f'(bind {name}Road{i} (`KismetMathLibrary.{merge}` '
               f'(`KismetMathLibrary.{op}` tA{i} tB{i}) '
               f'(`KismetMathLibrary.{merge}` {limits[0]} {limits[1]})))')
        body = _one(body, old, new)
    return body


def _clip_link(body, tag, start, end):
    # The enclosing AABB test already rejects parallel lines outside a slab.
    # Protect the divisor even when SelectFloat evaluates both arguments.
    pre = []
    for axis, a, b in zip('XY', start, end):
        d = tag + axis
        pre.extend([f'(bind {d} (- {b} {a}))',
                    f'(bind {d}Flat (< (`KismetMathLibrary.Abs` {d}) 0.00001))',
                    f'(bind {d}Div (`KismetMathLibrary.SelectFloat` 1.0 {d} {d}Flat))'])
        for suffix, bound in [('A', 'min'), ('B', 'max')]:
            pre.append(f'(bind {d}{suffix} (/ (- {bound}{axis} {a}) {d}Div))')
    for suffix, value, op, merge in [('Lo', '0.0', 'FMin', 'FMax'), ('Hi', '1.0', 'FMax', 'FMin')]:
        t = value
        for axis in 'XY':
            d = tag + axis
            t = (f'(`KismetMathLibrary.{merge}` {t} (`KismetMathLibrary.SelectFloat` {value} '
                 f'(`KismetMathLibrary.{op}` {d}A {d}B) {d}Flat))')
        pre.append(f'(bind {tag}{suffix} {t})')
    before, after = [], []
    for xy, side in [(start, 'Lo'), (end, 'Hi')]:
        for axis, c, a, b in zip('XY', xy, start, end):
            before.append(f'(+ base{axis} (* chartScale (`KismetMathLibrary.FClamp` {c} min{axis} max{axis})))')
            after.append(f'(+ base{axis} (* chartScale (`KismetMathLibrary.Lerp` {a} {b} {tag}{side})))')
    prefix = '(`self.DrawLine` ' + ' '.join(before)
    _require(body.count(prefix) == 1, f'unknown {tag} link')
    k = body.index(prefix)
    # Match the complete DrawLine without touching its colour or thickness.
    depth = 0
    for j in range(k, len(body)):
        depth += (body[j] == '(') - (body[j] == ')')
        if not depth:
            line = body[k:j+1].replace(prefix, '(`self.DrawLine` ' + ' '.join(after))
            return body[:k] + '\n'.join(pre) + f'\n(if (> {tag}Hi {tag}Lo) {line})' + body[j+1:]
    raise ValueError('Navigation: unbalanced line')


def _labels():
    def badge(x, y, w, h, size):
        return f'''(`self.DrawRect` (struct :`R` 0.007 :`G` 0.009 :`B` 0.008 :`A` 0.92) {x} {y} (* unit {w}) (* unit {h}))
(`self.DrawText` route17sText (struct :`R` 0.98 :`G` 0.81 :`B` 0.51 :`A` 1) (+ {x} (* unit 6.0)) (+ {y} (* unit 1.0)) "/Game/Logic/RayonText.RayonText" (* unit {size}) false)'''
    large = badge('(+ menuX (* unit 36.0))', '(+ menuY (* unit 94.0))', '87.0', '26.0', '0.415')
    small = badge('(+ centreX (* unit 32.0))', '(- centreY (* unit 78.0))', '66.0', '20.0', '0.33')
    return f'''(bind route17sText (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Conv_IntToString` (`KismetMathLibrary.Round` (* route17sCM 0.01))) " м"))
(if (`self.NavOpen`) {large} (else {small}))'''


def patch(hud):
    """Stage an in-memory copy, or fail before modifying the source."""
    if '(bind route17sCM ' in hud:
        _require(hud.count('(bind route17sCM ') == 1 and '(bind end17sHi ' in hud,
                 'partial previous patch')
        return hud
    start = '(set `self.SnapError` 1000000.0)'
    marker = '(if (and (> (`self.WayEast`) (+ minX 205.0))'
    _require(hud.count(start) == 2 and hud.count(marker) == 1, 'unknown waypoint structure')
    a, b = hud.index(start), hud.index(marker)
    body = hud[a:b]
    _require(body.count(_ARC) == 1 and body.count('(if (< wayDistance 450.0)') == 1, 'unknown route mode')
    segments = roads(hud)
    parameters = [m[0] for m in _FRACTIONS.finditer(body)]
    snap = body[:body.index(_ARC)]
    fingerprint = hashlib.sha256(re.sub(r'\s+', '', snap + ''.join(parameters)).encode()).hexdigest()
    _require(fingerprint == _GRAPH and len(segments) == len(parameters) == 36,
             'road geometry or route solver changed')
    body = _FRACTIONS.sub('', body)
    body = _one(body, _ARC, '\n'.join([_ARC, *parameters, _length(segments)]))
    for i, (p, q) in segments.items():
        if p[0] != q[0] and p[1] != q[1]:
            body = _clip_road(body, i, p, q)
    source = ('mapEast', 'southHere')
    target = ('(`self.WayEast`)', '(`self.WaySouth`)')
    body = _clip_link(body, 'direct17s', source, target)
    body = _clip_link(body, 'start17s', source, ('entryE', 'entryS'))
    body = _clip_link(body, 'end17s', ('exitE', 'exitS'), target)
    # Preserve HUD authoring when a later menu already has a distance readout.
    draw = hud[hud.index('(event `self.ReceiveDrawHUD`'):]
    if draw.count('wayDistance') == 3:
        body += _labels() + '\n'
    else:
        body = re.sub(r'(\(`KismetMathLibrary\.Round` \([*/] )wayDistance\b',
                      r'\1route17sCM', body)
    out = hud[:a] + body + hud[b:]
    _require(out.count('(') == out.count(')') and out.count('`self.DrawLine`') == hud.count('`self.DrawLine`'),
             'drawing structure changed')
    return out
