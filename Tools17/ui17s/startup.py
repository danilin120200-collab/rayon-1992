"""Generate a cook-only BP_BlockHUD source. Never write into SourceArt."""
import hashlib
import re
from itertools import groupby

# Fingerprints of standalone camera/verification scripts in the 17R BeginPlay.
# Unknown or modified routes belong to the author and always survive.
_ROUTES = {
    'Air15': '775d606ca04d0b9d076e',
    'Audit': '017d0bae98fce86fc6fd',
    'Balcony133': '32c5f4b2b00b8c16c6c0',
    'Balcony134': 'ffc0372c936a88f3dd88',
    'Board': 'bf33bb28c23f2e519216',
    'City14': '843408db300e273f2792',
    'City15': '8b5306d37966d4ecd75b',
    'Clear14': '46bc5ba2933a8fe2544f',
    'Climb12': '3d65a2c174ecb4d40309',
    'Climb135': '67dfdc42ac8b3153f783',
    'Club': '34d355516588d466871e',
    'ClubPerf': '48148ea9a313cafada39',
    'Cockpit': 'ab746b3345b3dd78e196',
    'Court132': 'a39e19ea9b4d253a4bfe',
    'Crash134': '62b2a200e01925019f5b',
    'Crush': '23916b9b85902ed53150',
    'Dent133': '710a74d1408f80fa7e75',
    'Details': '9c2850178f444c3401c2',
    'District17R': '94db5ac6dc88e386f17b',
    'Drift134': '2d0445af5c57907d50f3',
    'Duel': 'd397002fd0b80f5a6f40',
    'Escape': 'cfbf20845cef1f629d8a',
    'Film': 'e5b5a6451b209c40fe09',
    'Fitting': '574b5fb75d0acc1fcc80',
    'Fleet': 'fc9c748dcb5a7bf89152',
    'Fleet15': '9c753dae9b8d76e8b020',
    'Fleet17Q': '6bccce0ee4ed3d09da20',
    'Gate15': '9df3fa451044b0434469',
    'Glass': '71aeec5dd54e6cb90f6f',
    'Grass16': 'bdeddb14c61e4c11cf4a',
    'Green134': '12382703d900c199bfd6',
    'Gym132': '5d551b05556bf9cf7cf1',
    'Hair17Q': '93da3614fa6886d3dde7',
    'Home': 'cd7ecd91aa87588c5422',
    'Leaf16': '22c7a713a076a9b5e193',
    'Live132': 'f614a08725649fdc3a6a',
    'Locker133': '8048e39bd821b94e9d89',
    'Look16': '2523bca6026f45b1befd',
    'Meter17Q': '873062155b6c9b92003f',
    'Motion': 'cee127141d9f4b6fcadb',
    'Move134': 'c3452430e3f0cfef7fb7',
    'Orbit': '5295accb5fc248fb51ea',
    'Pace': '1a466708be65b04062dd',
    'Pads': '2179d43c8ba8e47147fb',
    'Parkour132': '43478f6b9fd2d0f92efe',
    'Pilot14': '05577ccfbc16a283a444',
    'Places': '8c567e2bfbfd59372831',
    'Plant134': 'a7c0d749c2ca4de74446',
    'Props14': 'f6a47bbdf1fe8b7ed317',
    'Pump14': '00fb949fd68c70420ab6',
    'Radio135': '25b130e2f816d057fe89',
    'Reach17Q': '3a356edaa2cb30a5d8af',
    'Repair': 'fe985d02ef8e5c0d1532',
    'RopeFilm': 'f0237c8e8573ca87bcde',
    'Ropes': '16dd767b3a925ca46d94',
    'Route': '0863b568a50bdd172b00',
    'Run16': 'b3f796ff5ca612657c47',
    'Scrape15': '1507ae203fef7807d639',
    'Shop': '25709aaad47efce3aa65',
    'Side17R': 'a5e32e2a9ad2f55659ad',
    'Skid133': '13815849165306bc89f2',
    'Spar': '26b6fc7c1a8d411af18e',
    'Stair16': '33efa32c7b0d4a3582be',
    'Steps': 'e7d53afffba0486b9723',
    'Steps17R': 'bd1185fbd634043199d1',
    'Street': '6638df582b9c0f905e56',
    'Stride133': '711200d60155adfd6422',
    'Studio': 'fcb4a053f07b73868d75',
    'Track16': 'c988dd35e63e43d5c28c',
    'Traffic': '20ec847870b38520fe2b',
    'Train': '0805f781f05e7b05d53e',
    'Trees16': '4a18562c7a29cbc6bb41',
    'Victor16': '9ba7fc46c2213a759dea',
    'Walk16': 'b7773c87ef01996efefa',
    'Wash134': 'd7bcdc4fce50f0871095',
    'West134': '082ea645666a5c7a1f5d',
    'Wind16': 'c4bd6d1e793ff53f17cb',
    'Workout': '4a6889a6d896860b4249',
    'Works14': 'd687b6d5d3e889c7e8c5',
    'Yard133': '32daff7f7fad9f34d1f6',
}
_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|`[^`]*`|[()"`]')
_EVENT = re.compile(r'\(event\s+`self\.ReceiveBeginPlay`(?=\s)')
_SWITCH = re.compile(r'\(if\s+\(`KismetSystemLibrary.ParseParam`\s+'
                     r'\(`KismetSystemLibrary.GetCommandLine`\)\s+"Rayon(\w+)"\)')
_KEY = re.compile(r'(Key[A-Z]_|Gain)(?:[A-Z]|\d+)')
_MARKER = '17S.Boot.'


def begin_play(source):
    """Return the bounds and direct executable forms of this event, never nested ifs."""
    depth = 0
    start = end = form = None
    children = []
    for token in _TOKEN.finditer(source):
        part = token.group()
        if part == '(':
            if depth == 0 and _EVENT.match(source, token.start()):
                if start is not None:
                    raise ValueError('Duplicate ReceiveBeginPlay')
                start = token.start()
            if depth == 1 and start is not None and end is None:
                form = token.start()
            depth += 1
        elif part == ')':
            depth -= 1
            if depth < 0:
                raise ValueError('Extra closing parenthesis')
            if start is not None and end is None:
                if depth == 1:
                    children.append((form, token.end()))
                if depth == 0:
                    end = token.end()
        elif len(part) == 1:
            raise ValueError('Unterminated quoted DSL token')
    if depth or not children or end is None:
        raise ValueError('Missing or incomplete ReceiveBeginPlay')
    return start, end, children


def _fingerprint(form):
    return hashlib.sha256(form.replace('\r\n', '\n').encode()).hexdigest()[:20]


def _switch(form):
    match = _SWITCH.match(form)
    return match[1] if match else ''


def _key_prefix(form):
    match = _KEY.fullmatch(_switch(form))
    return 'Rayon' + match[1] if match else ''


def _trace(section):
    return '(`KismetSystemLibrary.PrintString` "' + _MARKER + section + '" false true)\n'


def transform(source, *, profile='player', keep=()):
    """Optimise 17R or newer authoring DSL without changing another event."""
    if profile not in ('player', 'qa'):
        raise ValueError('profile must be player or qa')
    if isinstance(keep, str):
        keep = (keep,)
    keep = {key.removeprefix('Rayon') for key in keep}
    start, end, spans = begin_play(source)
    parts = [source[a:b] for a, b in spans]
    if _MARKER in source:
        raise ValueError('Already processed, supply the authoring graph')
    if keep - {_switch(part) for part in parts}:
        raise ValueError('Unknown QA switch in keep')
    before = {0: _trace('Begin')}
    # Instrument the actual phases. Block.Ready precedes slot restore in 17R.
    phases = [('Actors', '(`GameplayStatics.GetAllActorsWithTag`'),
              ('Audio', '(`GameplayStatics.SpawnSound2D`'),
              ('Ready', '(set `self.SlotTest14`')]
    for label, token in phases:
        index = next((i for i, part in enumerate(parts) if token in part), None)
        if index is not None:
            before[index] = before.get(index, '') + _trace(label)

    # Keep Unreal's case-insensitive ParseParam and the old last-value rule.
    # A missing prefix rules out every member of that group in one call.
    suffixes = {}
    for prefix, rows in groupby(range(len(parts)), key=lambda i: _key_prefix(parts[i])):
        if not prefix:
            continue
        indices = list(rows)
        first, last = indices[0], indices[-1]
        if len(indices) < 2 or any(source[spans[i][1]:spans[i+1][0]].strip()
                                   for i in indices[:-1]):
            continue
        before[first] = before.get(first, '') + (
            '(if (`KismetStringLibrary.Contains` (`KismetSystemLibrary.GetCommandLine`) "'
            + prefix + '" false false)\n')
        suffixes[last] = ')'
    output = []
    cursor = 0
    for i, (a, b) in enumerate(spans):
        output.extend((source[cursor:a], before.get(i, '')))
        flag = _switch(parts[i])
        if (profile == 'qa' or flag in keep or flag not in _ROUTES
                or _fingerprint(parts[i]) != _ROUTES[flag]):
            output.append(parts[i])
        output.append(suffixes.get(i, ''))
        cursor = b
    output.append(source[cursor:])
    result = ''.join(output)
    _, new_end, _ = begin_play(result)
    if result[:start] != source[:start] or result[new_end:] != source[end:]:
        raise ValueError('Changes outside BeginPlay')
    return result
