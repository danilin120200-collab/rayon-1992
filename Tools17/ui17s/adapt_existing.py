"""Produce a candidate graph for a later, locally edited UI without replacing it."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re
import sys
import hud
import nav
import startup

def prepare(source, *, profile='player', include_navigation=True):
    # This route NEVER installs the native front end or removes an existing UI.
    # Abort on unfamiliar event ownership. Only prune fingerprinted QA sequences.
    a,b,_=startup.begin_play(source)
    if a>=source.index('(event '+chr(96)+'self.ReceiveDrawHUD') or source.count('World15.Visible')!=1:
        raise ValueError('Unknown gameplay loading protocol')
    output=startup.transform(source,profile=profile)
    if include_navigation:
        output=nav.patch(output)
    output=hud.clean_aa(output)
    startup.begin_play(output)
    for token in ('SaveGameToSlot','LoadGameFromSlot','SetGamePaused','QuitGame',
                  'SetInputMode_GameAndUIEx','OpenLevel','World15.Visible','StoryVersion'):
        if source.count(token)!=output.count(token):
            raise ValueError('Changed integration point: '+token)
    # Verify that no author-defined HUD fields were lost in the menu itself.
    marker='(event '+chr(96)+'self.ReceiveDrawHUD'
    before, after=(s[s.index(marker):] for s in (source,output))
    fields=lambda s:set(re.findall(r'\x60self\.([A-Za-z0-9_]+)\x60',s))
    if fields(before)!=fields(after):
        raise ValueError('Changed HUD interface: '+str(fields(before)^fields(after)))
    return output

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path,help='Local SourceArt/Block16.dsl')
    parser.add_argument('out',type=Path,help='New directory outside the authoring project')
    parser.add_argument('--profile',choices=('player','qa'),default='player')
    parser.add_argument('--startup-only',action='store_true',help='Preserve map expressions in a divergent map revision')
    args=parser.parse_args()
    src=args.source.resolve()
    out=args.out.resolve()
    if out.exists() or out.is_relative_to(src.parent.parent):
        raise ValueError('Choose a new directory outside the project')
    body=src.read_text('utf-8-sig')
    candidate=prepare(body, profile=args.profile, include_navigation=not args.startup_only)
    sha=lambda s:hashlib.sha256(s.encode()).hexdigest()
    stats=lambda s:dict(sha256=sha(s),bytes=len(s.encode()),delays=s.count('KismetSystemLibrary.Delay'))
    summary={'before':stats(body),'after':stats(candidate),'profile':args.profile,'navigation':not args.startup_only}
    patch=difflib.unified_diff(body.splitlines(True),candidate.splitlines(True),
                               'a/SourceArt/Block16.dsl','b/SourceArt/Block16.dsl')
    out.mkdir(parents=True,exist_ok=False)
    (out/'Block16.candidate.dsl').write_text(candidate,'utf8',newline='\n')
    (out/'Block16.diff').write_text(''.join(patch),'utf8',newline='\n')
    (out/'summary.json').write_text(json.dumps(summary,indent=2),'utf8')
    print(json.dumps(summary))

if __name__=='__main__':
    try:main()
    except (OSError,ValueError) as err:sys.exit(str(err))
