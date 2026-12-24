"""Build the author's 17S HUD without installing another UI or editing the project."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import boot_live
import nav
import nav_live
import pause_live
import prefs_live
import startup

BASE = '2cfad8e64482d2f25a3df97fe35e451ce46cb29a423174bde6f3e52e52150998'
ORIGINAL = HERE / 'live17s/Block16.dsl'
PROFILE = ('player', 'qa')
EVENTS = ['ReceiveBeginPlay', 'ReceiveTick', 'ReceiveDrawHUD']


def digest(text):
    return hashlib.sha256(text.encode('utf8')).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def summary(graph):
    a, b, _ = startup.begin_play(graph)
    return dict(sha256=digest(graph), total_bytes=len(graph.encode()),
                begin_bytes=len(graph[a:b].encode()),
                delays=graph.count('`KismetSystemLibrary.Delay`'),
                roads=len(nav.roads(graph)),
                poi=len(set(re.findall(r'\(if visiblePOI(\d+)\b', graph))))


def validate(source, out, profile):
    for text in (source, out):
        startup.begin_play(text)
        require(re.findall(r'\(event `self\.(\w+)`', text) == EVENTS, 'Changed event layout')
    # No new asset references, settings serialization or story format.
    def persistent(graph):
        return Counter(re.findall(r'\(set `/Game/Logic/BP_YardOptions\.[^`]+` [^\n]*', graph))
    require(persistent(source) == persistent(out), 'Updated settings or save schema')
    for tok in ('`GameplayStatics.SaveGameToSlot`', '`GameplayStatics.LoadGameFromSlot`',
                'World15.Visible', 'Nav.Open', 'Nav.Resume', '`GameplayStatics.SetGamePaused`',
                '`GameplayStatics.OpenLevel`', '"RayonSettings17"', '`self.DrawTexture`',
                '`self.DrawLine`', '`GameUserSettings.SetVSyncEnabled`', '"r.VSync "',
                '"t.MaxFPS "', '`self.AtlasDistance17S`', '`self.P17LobbyFPS`',
                '`self.Radio135` fm135', '`GameplayStatics.SpawnSound2D`',
                '"UI17Background"', '"UI17Ready"', '"UI17Home"', '"UI17Reload"'):
        require(source.count(tok) == out.count(tok) > 0, 'Lost integration point ' + tok)
    for pattern in [r'`self\.(\w+)`', r'"/Game/([^"]+)"']:
        require(not set(re.findall(pattern, out)) - set(re.findall(pattern, source)),
                'Unexpected Blueprint dependency')
    draw = pause_live.TICK
    fields = lambda x: set(re.findall(r'`self\.(\w+)`', x.split(draw)[1]))
    require(fields(source) == fields(out), 'Changed HUD member set')
    require(nav.roads(source) == nav.roads(out) and len(nav.roads(out)) == 36, 'Roads changed')
    require('r.PostProcessAAQuality' not in out, 'Obsolete AA command')
    require(out.count('`GameUserSettings.SaveSettings`') == 1, 'Expected one settings writer')
    require(out.count('`KismetSystemLibrary.Delay`') == (56 if profile == 'player' else 1377),
            'Unexpected boot instrumentation')
    for marker in ('17S.Boot.Begin', '17S.Boot.Actors', '17S.Boot.Audio', '17S.Boot.Ready',
                   'RayonBench', 'RayonAtlas17S', 'RayonPrefsCheck17S', 'RayonPanels17S'):
        require('"' + marker + '"' in out, 'Missing ' + marker)


def prepare(source, profile='player'):
    require(profile in PROFILE, 'Choose player or qa')
    require(digest(source) == BASE, 'Unknown Block16.dsl. Keep this revision and merge manually.')
    out = boot_live.transform(source, profile)
    if profile == 'player':
        # Removing a test block may leave just its indentation on a line.
        out = re.sub(r'(?m)^[ \t]+$', '', out)
    for patch in (nav_live.patch, prefs_live.patch, pause_live.patch):
        out = patch(out)
    if profile == 'qa':
        import fps_live
        out = fps_live.instrument(out)
    validate(source, out, profile)
    return out


def export(source, folder, profile):
    before = source.read_text('utf-8-sig')
    body = prepare(before, profile)
    folder.mkdir(parents=True, exist_ok=False)
    (folder / 'Block16.dsl').write_bytes(body.encode())
    report = dict(profile=profile, base=summary(before), candidate=summary(body))
    (folder / 'graph.json').write_text(json.dumps(report, indent=2) + '\n', 'utf8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--source', type=Path, default=ORIGINAL)
    parser.add_argument('--profile', choices=PROFILE, default='player')
    args = parser.parse_args()
    try:
        print(json.dumps(export(args.source, args.destination, args.profile), indent=2))
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
