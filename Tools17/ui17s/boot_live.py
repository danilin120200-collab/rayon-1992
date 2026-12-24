"""Cook-only BeginPlay pass for the 17S HUD with native settings and atlas."""
from collections import Counter

if __package__:
    from . import startup
else:
    import startup

# These switches drive the live menu, save roundtrip and map automation.
# Some are settings assignments rather than top-level QA conditionals.
_REQUIRED = ('Bench', 'Menu', 'Reload', 'Way', 'Way134', 'Saves14')
_PHASES = ('Begin', 'Actors', 'Audio', 'Ready')


def transform(source: str, profile='player') -> str:
    """Keep author code intact, including edited or ambiguous test sequences."""
    start, end, rows = startup.begin_play(source)
    boot = source[start:end]
    if '"RayonSettings17"' not in boot or '`self.AtlasZoom17S`' not in boot:
        raise ValueError('Expected the 17S settings and atlas in BeginPlay')
    for flag in _REQUIRED:
        if f'"Rayon{flag}"' not in boot:
            raise ValueError('Missing startup scenario Rayon' + flag)

    # Keep both copies when a local edit reuses a former test switch.
    forms = [source[a:b] for a, b in rows]
    flags = [startup._switch(form) for form in forms]
    counts = Counter(flags)
    keep = {key for key, n in counts.items() if key and (n > 1 or key in _REQUIRED)}
    result = startup.transform(source, profile=profile, keep=keep)

    # 17S replaced the old command-line gains/key groups with a settings slot.
    # No regrouping, reorder, partial edits or new wrappers are expected here.
    expected = [form for flag, form in zip(flags, forms)
                if profile == 'qa' or flag in keep or flag not in startup._ROUTES
                or startup._fingerprint(form) != startup._ROUTES[flag]]
    new_start, new_end, new_rows = startup.begin_play(result)
    if source[:start] != result[:new_start] or source[end:] != result[new_end:]:
        raise ValueError('Unexpected changes outside 17S BeginPlay')
    actual = [result[a:b] for a, b in new_rows]
    markers = [startup._trace(label).strip() for label in _PHASES]
    if [form for form in actual if form in markers] != markers:
        raise ValueError('Unexpected 17S startup phase order')
    if [form for form in actual if form not in markers] != expected:
        raise ValueError('Unexpected changes to 17S BeginPlay statements')
    return result
