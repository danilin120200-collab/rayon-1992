from pathlib import Path
import difflib,sys
scratch=Path(__file__).parent
before=(scratch/'driverBefore17l.dsl').read_text('utf8')
after=(scratch/'driverAfter17l.dsl').read_text('utf8')
mask='(@/Game/Logic/BP_BlockHUD.Washing134@ session)'.replace('@',chr(96))
gate=('(and '+mask+' (< (@/Game/Logic/BP_BlockHUD.WashTime134@ session) 4.2))').replace('@',chr(96))

stream=sys.stdout
if True:
    canon_gate=gate.replace(' session)',' _asbp_block_hud)')
    canon_mask=mask.replace(' session)',' _asbp_block_hud)')
    assert after.count(canon_gate)==3
    reverted=after.replace(canon_gate,canon_mask)
    check={'__name__':'graph_verification'}
    exec((scratch/'car17i/verifygraph.py').read_text('utf8'),check)
    norm=check['normalize']
    a,b=norm(before)
    c,d=norm(reverted)
    print('normalized',len(a),len(c),len(b),len(d),a==c,b==d,file=stream)
    if a!=c: print(list(set(a)-set(c))[:3],list(set(c)-set(a))[:3],file=stream)
    if b!=d: print(list(difflib.unified_diff(b,d,n=0))[:12],file=stream)
    assert a==c and b==d
import hashlib, json
assert after.count(canon_gate)==3
def digest(b):return hashlib.sha256(b).hexdigest()
result={
    'graph':'/Game/Logic/BP_YardDriver17',
    'before':digest(before.encode('utf8')),
    'after':digest(after.encode('utf8')),
    'allowedChange':canon_gate,
    'count':after.count(canon_gate),
    'bindingsMatched':len(a),
    'otherLinesMatched':len(b),
    'originalFacePreserved':(scratch/'backup17iStart/A17_FaceBrushC.uasset').read_bytes()==(scratch.parent/'lab17/Rayon1992/Content/Motion17/A17_FaceBrushC.uasset').read_bytes()
}
assert result['originalFacePreserved']
(scratch/'GraphProof17L.json').write_text(json.dumps(result, indent=2)+'\n','utf8')
