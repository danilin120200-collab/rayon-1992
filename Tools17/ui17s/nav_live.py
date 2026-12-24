"""Conservative transform of the authored 17S atlas. No Blueprint fields added."""
import hashlib
import re

if __package__:
    from . import nav
else:
    import nav


# Geometry, snap, distance, route and all three links. Ignore indentation and
# line endings. A different solver is a merge conflict, never a fallback to 17R.
_BEFORE = 'cfaf2a5073fa054909a4b12af8975802f25d4cf503060efa1170bef5e0bee938'
_AFTER = '8e4612139e59f7f3bb410acfd032bb3602e6d73e66ef49bd82bfe15b17651c23'
_HELD = '(and atlasValid17S atlasHeld17S (not (`self.AtlasMoved17S`))'
_RELEASE = '(and atlasValid17S (not (`self.AtlasMoved17S`))'
_MARK = '(bind pinSize17S (* 21.0 inkPx17S))'


def _digest(text):
    return hashlib.sha256(re.sub(r'\s+', '', text).encode()).hexdigest()


def _route(body):
    # 17S already sums the distance on every segment, including the ring.
    # After clipping, hi - lo is only the *visible* portion. Use the original
    # fractions for distances on diagonals. Preserve the 17S ring calculation.
    for i, (a, b) in nav.roads(body).items():
        if a[0] != b[0] and a[1] != b[1]:
            body = nav._one(body, f'(- hiRoad{i} loRoad{i})',
                            f'(`KismetMathLibrary.Abs` (- tA{i} tB{i}))')
            body = nav._clip_road(body, i, a, b)
    start = ('mapEast', 'southHere')
    end = ('(`self.WayEast`)', '(`self.WaySouth`)')
    body = nav._clip_link(body, 'direct17s', start, end)
    body = nav._clip_link(body, 'start17s', start, ('entryE', 'entryS'))
    return nav._clip_link(body, 'end17s', ('exitE', 'exitS'), end)


def _markers():
    # Project onto the edge along the ray from the player. Independently
    # clamping U/V sends distant points to the wrong corner of the mini-map.
    for name in ('pin', 'car'):
        x, y = (f'(/ (`KismetMathLibrary.Abs` {name}{axis}17S) atlasClip{bound}17S)'
                for axis, bound in zip('UV', 'XY'))
        yield f'(bind {name}Div17S (`KismetMathLibrary.FMax` 1.0 (`KismetMathLibrary.FMax` {x} {y})))'


def _changes():
    # A short drag can cross the threshold on the release frame. The parent
    # AtlasPan17S guard still requires a genuine mouse down inside the atlas.
    yield _HELD, _RELEASE
    yield _MARK, '\n      '.join([*_markers(), _MARK])
    for name in ('pin', 'car'):
        for axis, bound in zip('UV', 'XY'):
            coord = name + axis + '17S'
            limit = 'atlasClip' + bound + '17S'
            yield (f'(`KismetMathLibrary.FClamp` {coord} (- 0.0 {limit}) {limit})',
                   f'(/ {coord} {name}Div17S)')


def patch(source: str) -> str:
    """Return a fully validated atlas patch or reject the source intact."""
    start = '(bind guideFrom '
    stop = '(if visiblePOI0'
    nav._require(source.count(start) == source.count(stop) == 1, 'expected authored 17S atlas')
    a, b = source.index(start), source.index(stop)
    digest = _digest(source[a:b])
    nav._require(digest in (_BEFORE, _AFTER), 'unknown 17S route or partial edit')
    out = source
    if digest == _BEFORE:
        body = _route(source[a:b])
        nav._require(_digest(body) == _AFTER, 'unexpected route output')
        out = source[:a] + body + source[b:]
        for old, new in _changes():
            out = nav._one(out, old, new)
    for old, new in _changes():
        nav._require(out.count(new) == 1 and out.count(old) == new.count(old),
                     'partial atlas edit near ' + old[:48])
    nav._require(out.count('(') == out.count(')') and
                 out.count('`self.DrawLine`') == source.count('`self.DrawLine`') and
                 out.count('`self.AtlasDistance17S`') == source.count('`self.AtlasDistance17S`'),
                 'unexpected drawing structure')
    return out
