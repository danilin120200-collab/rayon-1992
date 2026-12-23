"""Cabin eye position for the fitted Victor jacket, preserving shakes, FM pan and exterior shots."""
def patch(s):
    if 'cabShift17N' in s:
        assert 'cabOffset17N' in s
        return s
    def once(src,dest):
        nonlocal s
        src=src.replace('@',chr(96))
        dest=dest.replace('@',chr(96))
        assert s.count(src)==1,src
        s=s.replace(src,dest)
    once('(or (@self.LensShift17E@) pumping17 radioLook17)','(or (@self.LensShift17E@) pumping17 interior17)')
    once('(set @self.LensShift17E@ (or pumping17 radioLook17))','(set @self.LensShift17E@ (or pumping17 interior17))')
    once('(bind off17 (@KismetMathLibrary.MakeVector@ (* -33.0 pan17) 0.0 (* 12.0 pan17)))',
         '''(bind cabDown17N (@KismetMathLibrary.FClamp@ (/ (* -1.0 (@/Game/Logic/BP_BlockHUD.LookUp@ session)) 32.0) 0.0 1.0))
              (bind cabTurn17N (@KismetMathLibrary.FClamp@ (/ (@KismetMathLibrary.Abs@ (@/Game/Logic/BP_BlockHUD.LookSide@ session)) 45.0) 0.0 1.0))
              (bind cabLean17N (@KismetMathLibrary.FClamp@ (+ cabDown17N (* 0.65 cabTurn17N cabTurn17N) (* 0.23 glide17 glide17)) 0.0 1.0))
              (bind cabBlend17N (* cabLean17N cabLean17N (- 3.0 (* 2.0 cabLean17N))))
              (bind cabSide17N (/ (@/Game/Logic/BP_BlockHUD.LookSide@ session) 51.0))
              (bind cabShift17N (@KismetMathLibrary.MakeVector@ (- (- -1.4 (* 8.8 cabBlend17N)) (* 3.5 cabSide17N cabSide17N)) (- 3.1 (* 7.5 cabSide17N)) (- -0.65 (* 2.45 cabBlend17N))))
              (bind cabWorld17N (@KismetMathLibrary.TransformDirection@ (@Actor.GetTransform@ (@self.Shell17C@)) cabShift17N))
              (bind cabOffset17N (@KismetMathLibrary.InverseTransformDirection@ (@Actor.GetTransform@ (@/Game/Logic/BP_BlockHUD.Follow@ session)) cabWorld17N))
              (bind off17 (@KismetMathLibrary.SelectVector@ cabOffset17N (@KismetMathLibrary.MakeVector@ (* -33.0 pan17) 0.0 (* 12.0 pan17)) interior17))''')
    return s

if __name__=='__main__':
    from pathlib import Path
    p=Path(__file__).resolve().parents[2]/'lab17/Rayon1992/SourceArt/YardDriver17.dsl'
    src=p.read_text('utf-8-sig')
    s=patch(src)
    assert patch(s)==s and s.count('(')==s.count(')')
    print('Cab lens patch verified',len(s)-len(src))
