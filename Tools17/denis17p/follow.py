"""Corrections against the live 17P graph, including restored completed apple trades.

The moving crouch blend and loop share their low-speed threshold.  Capture
the choice only at endpoints so changing direction mid-transition stays smooth.
"""
from pathlib import Path


def patch(s):
    def replace(src, dst):
        nonlocal s
        src, dst = (a.replace('@', chr(96)) for a in (src, dst))
        if s.count(dst) == 1 and not s.count(src):
            return
        assert s.count(src) == 1 and not s.count(dst), src
        s = s.replace(src, dst, 1)

    assert s.count('(and ordinary17 folded134 (> speed17 18.0))') == 1
    replace('(set @self.StepBend17P@ (> speed17 28.0))',
            '(set @self.StepBend17P@ (> speed17 18.0))')
    # A restored save already has Given but does not have a live handoff.
    # The initial greeting or idle may be looping. Do not wait for it to
    # finish. Conversely, never cut off a handoff which is still playing.
    replace('''(if (and finishedTrade17P (@self.NeighborTaking17@) (not (@self.Thanks17P@)) (not (@SkeletalMeshComponent.IsPlaying@ (@self.NeighborBody17@))))
      (set @self.Thanks17P@ true)''',
            '''(if (and finishedTrade17P (not (@self.Thanks17P@)) (or (not (@self.NeighborTaking17@)) (not (@SkeletalMeshComponent.IsPlaying@ (@self.NeighborBody17@)))))
      (set @self.NeighborWaving17@ false)
      (set @self.Thanks17P@ true)''')
    replace('''(if (and (not (@self.NeighborTaking17@)) (or (== (@/Game/Logic/BP_BlockHUD.ReachKey@ session) 7) (@/Game/Logic/BP_BlockHUD.Given@ session)))''',
            '''(if (and (not (@self.NeighborTaking17@)) (not (@self.Thanks17P@)) (== (@/Game/Logic/BP_BlockHUD.ReachKey@ session) 7))''')
    assert s.count('(') == s.count(')')
    for key in ('17P.Neighbor.Rest', 'NPC17.Viktor.Take', 'A17_ThanksP.A17_ThanksP'):
        assert s.count(key) == 1, key
    return s


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[2]
    original = (root / 'lab17/Rayon1992/SourceArt/YardDriver17.dsl').read_text('utf-8-sig')
    out = patch(original)
    assert patch(out) == out
    print('Follow-up OK, graph length', len(out))
