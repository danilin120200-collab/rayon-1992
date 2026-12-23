"""Integrate training as a HUD-driven visual state, without changing input,
interaction timing, scoring, camera, collision or ownership of the bag swing."""
from pathlib import Path
import re
def script(src):
    src=re.sub(r'@([A-Za-z0-9_]+)',r'(`/Game/Logic/BP_BlockHUD.\1` session)',src)
    return re.sub(r'(?<!\S)M\.([A-Za-z0-9_]+)',r'`KismetMathLibrary.\1`',src.replace('(M.', '( M.')).replace('( `','(`')
def patch(s):
    def unique(old,new):
        nonlocal s
        assert s.count(old)==1,(old,s.count(old))
        s=s.replace(old,new)
    unique('(bind home17 ', '(bind homeBaseFight17 ')
    unique('(bind heading17 ', '(bind headingBaseFight17 ')
    marker='(bind interior17 '
    unique(marker,script("""(bind fightSpeedN (M.FClamp (* @PracticeTime 2.7777778) 0.0 1.0))
       (bind guardEaseN (* fightSpeedN fightSpeedN (- 3.0 (* 2.0 fightSpeedN))))
       (bind fightOriginN (- (M.VLerp @StartPoint @Station guardEaseN) (0.0 0.0 89.2)))
       (bind lineSpeedN (M.FClamp (* @ThreadTime 3.125) 0.0 1.0))
       (bind lineEaseN (* lineSpeedN lineSpeedN (- 3.0 (* 2.0 lineSpeedN))))
       (bind lineStartN (+ (- @StartPoint (0.0 0.0 89.2)) (M.RotateAngleAxis (45.0 0.0 0.0) @MoveYaw (0.0 0.0 1.0))))
       (bind lineOriginN (M.VLerp lineStartN (M.MakeVector @LineX 12400.0 70.95) lineEaseN))
       (bind home17 (M.SelectVector lineOriginN (M.SelectVector fightOriginN homeBaseFight17 @Practice) @Threading))
       (bind heading17 (M.SelectFloat @MoveYaw headingBaseFight17 (or @Threading @Practice)))
       """)+marker)
    unique(script('(if @Practice (set `self.Goal17` 9) (set `self.HeroRate17` 1.0))'),
          script("""(if @Practice (set `self.Goal17` 9) (set `self.HeroRate17` 0.0))
       (if @Threading (set `self.Goal17` 36) (set `self.HeroRate17` 0.0))"""))
    def start(index,name,loop='false'):
        return f'(if (== (`self.HeroState17`) {index}) (`SkeletalMeshComponent.PlayAnimation` (`self.HeroMesh17`) "/Game/Motion17/A17_{name}.A17_{name}" {loop}) (`KismetSystemLibrary.PrintString` "Hero17.Anim.A17_{name}" false true))'
    unique(start(9,'Box','true'),start(9,'GloveRoundN')+'\n           '+start(36,'GloveRopesN'))
    unique('"/Game/Motion17/A17_MishaF.A17_MishaF" true','"/Game/Motion17/A17_GlovePartnerN.A17_GlovePartnerN" false')
    marker='(`SkeletalMeshComponent.SetPlayRate` (`self.HeroMesh17`) (`self.HeroRate17`))'
    unique(marker,script("""(if (== (`self.HeroState17`) 36)
          (`SkeletalMeshComponent.SetPosition` (`self.HeroMesh17`) (M.FClamp @ThreadTime 0.0 2.45) false))
       (if (== (`self.HeroState17`) 9)
          (bind boxingBeatN (* 2.0 (M.Fraction (* @PracticeTime 0.50))))
          (bind boxingEntryN (M.SelectFloat (+ 2.033333333 @PracticeTime) boxingBeatN (< @PracticeTime 0.36)))
          (bind boxingRelaxN (M.SelectFloat (+ 2.033333333 (M.FClamp (- 9.95 @PracticeTime) 0.0 0.36)) boxingEntryN (and @Sparring (> @PracticeTime 9.59))))
          (bind boxingEvadeN (M.SelectFloat (+ 4.0 @CounterBeat) boxingRelaxN (> (M.Abs @CounterBeat) 0.002)))
          (bind boxingBaseN (M.SelectFloat 10.8 (M.SelectFloat 9.6 (M.SelectFloat 8.4 (M.SelectFloat 7.2 6.0 (== @PunchStyle 1)) (== @PunchStyle 2)) (== @PunchStyle 3)) (== @PunchStyle 4)))
          (bind boxingClockN (+ boxingBaseN (M.SelectFloat 0.6 0.0 @Cross) (M.FClamp @PunchTime 0.0 0.54)))
          (`SkeletalMeshComponent.SetPosition` (`self.HeroMesh17`) (M.SelectFloat boxingClockN boxingEvadeN (> @PunchTime 0.0)) false))
       """)+marker)
    a=s.index('(bind (mxF myF mzF)')
    b=s.index(' false))',s.index('(`SkeletalMeshComponent.SetPosition` (`self.BonesFMisha`)',a))+len(' false))')
    unique(s[a:b],script("""(bind entryPartnerN (M.FClamp @PartnerStep 0.0 1.0))
    (bind markPartnerN (M.Lerp 12670.0 12448.0 entryPartnerN))
    (`Actor.K2_SetActorLocationAndRotation` (`self.ArtistFMisha`) (M.MakeVector -1720.0 markPartnerN 70.89) (M.MakeRotator 0.0 0.0 180.0) false true)
    (bind readyPartnerN (+ 6.1 (* 2.0 (M.Fraction (* now 0.50)))))
    (bind coverPartnerN (M.FClamp (* (- 0.196 (M.Abs (- @PunchTime 0.205))) 6.4) 0.0 1.0))
    (bind parryPartnerN (+ 5.066666667 (* (M.SelectFloat -1.0 1.0 @Cross) coverPartnerN coverPartnerN (- 3.0 (* 2.0 coverPartnerN)))))
    (bind holdPartnerN (M.SelectFloat parryPartnerN readyPartnerN (and @Sparring (> @PunchTime 0.0))))
    (bind hitPartnerN (M.SelectFloat (+ 3.033333333 @CounterBeat) holdPartnerN (> (M.Abs @CounterBeat) 0.002)))
    (`SkeletalMeshComponent.SetPosition` (`self.BonesFMisha`) (M.SelectFloat (* 2.0 entryPartnerN) hitPartnerN (and (> entryPartnerN 0.001) (< entryPartnerN 0.999))) false))"""))
    assert s.count('(')==s.count(')') and '@' not in s and '(M.' not in s
    return s
if __name__=='__main__':
    text=(Path(__file__).resolve().parents[2]/'lab17/Rayon1992/SourceArt/YardDriver17.dsl').read_text('utf8')
    data=patch(text)
    print('motion driver',len(data)-len(text),'bytes added')
