"""Trace the actual round-trip driver nodes. Correlate with the Win64 radio and horn tests."""
import re
from pathlib import Path
w=Path(__file__).resolve().parent
s=(w/'after17rDriver.dsl').read_text('utf8')
def bound(pattern):
    return re.search(r'\(bind (\w+) '+pattern+r'\)',s)[1]
radio=bound(r'\(> \(@/Game/Logic/BP_BlockHUD.PressFM14@ _asbp_block_hud\) \w+\)'.replace('@',chr(96)))
shift=bound(r'\(> \(@self.ShiftEnd17P@\\?\) \w+\)'.replace('@',chr(96)))
busy=bound(r'\(or \(not \w+\) '+radio+' '+shift+r' \(@self.QueueFM17P@\) \(@/Game/Logic/BP_BlockHUD.NavOpen@ _asbp_block_hud\)\)'.replace('@',chr(96)))
assert re.search(r'\(and \w+ \(not '+busy+r'\) \(not \(@self.HornBlocked17R@\)\)\)'.replace('@',chr(96)),s)
section=s[s.index('(if '+busy+'\n          (if '):]
block=section[:section.index('\n        (if '+busy+'\n          _')]
for token in ['(set @self.HornBlocked17R@ true)','(@AudioComponent.Stop@ (@self.Tone17N@))','17R.Horn.Cancel','(set @self.ToneOpen17N@ false)','(set @self.ToneUntil17N@ 0.0)','(set @self.HornPose17Q@ 0.0)','(set @self.HornUntil17Q@ 0.0)']:
    assert token.replace('@',chr(96)) in block,token
print('Shared radio/gear cancel branch and latch verified in compiled graph',busy)

def verify(case, action, end):
    log=(w/('run17_'+case+'.log')).read_text('utf-8-sig',errors='replace')
    assert ' -NoSound' not in log and 'LogExit: Exiting' in log and end in log, case
    lines=re.findall(r'\]\[\s*(\d+)\]LogBlueprintUserMessages: \[.+?\] (.+)',log)
    def frame(name):
        return next((i,int(f)) for i,(f,msg) in enumerate(lines) if msg.strip()==name)
    start,pressed=frame('17N.Horn.On')
    trigger,expected=frame(action)
    stop,actual=frame('17R.Horn.Cancel')
    assert start<trigger<=stop and expected==actual, (case,pressed,expected,actual)
    assert not any(m.strip()=='17N.Horn.Release' for _,m in lines[start:stop])
    if action=='FM135.Off':
        assert frame('Hero17.Anim.A17_RadioR')[1]==actual
        assert sum(m.strip()=='Hero17.Anim.A17_RadioR' for _,m in lines)==2
    print(case, 'pressed',pressed,'cancelled',actual,'on',action)

verify('r2HornBusy','17P.Shift.FromTo','Test.Rim')
verify('r2RadioAudio','FM135.Off','Test.Radio135')
