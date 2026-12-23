"""Viktor's courtyard encounter in the existing Block HUD graph.

The tagged MetaHuman is the visible skin. The original actor remains the
gameplay anchor for car impacts, apple ownership, save games and old actions.
No file or asset is changed on import. The caller owns all saving and compilation.
"""
import re
from pathlib import Path

IDLE = "/Game/Motion17/A17_Idle"
GREET = "/Game/Motion17/A17_Greet"
TAKE = "/Game/Motion17/A17_Take"
FIELDS = {
    "double": "NeighborHeading17 NeighborSeen17 NeighborSince17 NeighborCool17 NeighborHello17 NeighborTalk17",
    "bool": "NeighborActive17 NeighborNoticed17 NeighborGreeted17 NeighborWaving17 NeighborTaking17",
}


def install_fields(hud, var):
    """Run after resume08. Compile the HUD once after installing all fields."""
    import unreal as u
    bp = u.BlueprintEditorLibrary
    for kind, names in FIELDS.items():
        for key in names.split():
            var(hud, key, kind)
    existing = {str(n) for n in bp.list_member_variable_names(hud)}
    for name, pin in (
        ("NeighborActor17", bp.get_object_reference_type(u.Actor)),
        ("NeighborBody17", bp.get_object_reference_type(u.SkeletalMeshComponent)),
        ("NeighborPalm17", bp.get_struct_type(u.Vector.static_struct())),
    ):
        if name not in existing:
            assert bp.add_member_variable(hud, name, pin), name


def _asset(name):
    if not name or not re.fullmatch(r"/[A-Za-z0-9_/]+(?:\.[A-Za-z0-9_]+)?", str(name)):
        raise ValueError(f"Expected UE content path, got {name!r}")
    return name if "." in name else name + "." + name.rsplit("/", 1)[-1]


def _dsl(code):
    owners = {"A": "Actor", "G": "GameplayStatics", "M": "KismetMathLibrary",
              "K": "KismetSystemLibrary", "S": "SkeletalMeshComponent", "C": "SceneComponent"}
    code = re.sub(r"\b([AGMKSC])\.(\w+)", lambda m: "~" + owners[m[1]] + "." + m[2] + "~", code)
    code = re.sub(r"@(\w+)", r"(~self.\1~)", code)
    code = re.sub(r"(?<!:)!(\w+)", r"~self.\1~", code)
    return code.replace("~", chr(96))


def _camera_route():
    # Reuse AutoMode 9 and real TriggerUse. No inventory or quest state is faked.
    # Turn off the campaign autosave for this command-line test only.
    return """
 (if (K.ParseParam (K.GetCommandLine) "RayonNeighbor17")
   (set !StoryEnabled134 false) (set !AutoMode 9) (set !Photo false)
   (K.Delay 1.14)
   (A.K2_SetActorLocationAndRotation actor (197.0 742.0 96.0) (struct :~Yaw~ -34.0) false true)
   (~Controller.SetControlRotation~ pad (struct :~Yaw~ -34.0))
   (set !MoveYaw -34.0) (set !PelvisYaw -34.0) (set !HeadingSet true)
   (set !Goal (121.0 467.0 141.0)) (set !LeavePoint (283.0 685.0 108.0)) (set !TestTimer 64.0)
   (K.Delay 1.03) (K.ExecuteConsoleCommand "Shot")
   (K.Delay 0.21) (set !Photo true)
   (set !Goal (270.0 768.0 166.0)) (set !LeavePoint (368.2 626.0 159.0)) (set !TestTimer 32.0)
   (K.Delay 0.53) (K.ExecuteConsoleCommand "Shot")
   (K.Delay 0.61) (set !Photo false)
   (A.K2_SetActorLocationAndRotation actor (292.0 694.0 96.0) (struct :~Yaw~ -41.7) false true)
   (~Controller.SetControlRotation~ pad (struct :~Yaw~ -41.7))
   (set !MoveYaw -41.7) (set !PelvisYaw -41.7)
   (set !Goal (207.0 495.0 158.0)) (set !LeavePoint (330.0 660.0 126.0)) (set !TestTimer 58.0)
   (K.Delay 0.33) (set !TriggerUse true) (K.Delay 1.93) (K.ExecuteConsoleCommand "Shot")
   (K.Delay 0.22)
   (A.K2_SetActorLocationAndRotation actor (469.0 827.0 93.0) (struct :~Yaw~ 17.76) false true)
   (~Controller.SetControlRotation~ pad (struct :~Yaw~ 17.76))
   (set !MoveYaw 17.76) (set !PelvisYaw 17.76)
   (set !Goal (400.0 678.0 173.0)) (set !LeavePoint (521.0 838.0 139.0)) (set !TestTimer 57.0)
   (K.Delay 0.65) (set !TriggerUse true) (K.Delay 1.32)
   (A.K2_SetActorLocationAndRotation actor (292.0 694.0 96.0) (struct :~Yaw~ -41.7) false true)
   (~Controller.SetControlRotation~ pad (struct :~Yaw~ -41.7))
   (set !MoveYaw -41.7) (set !PelvisYaw -41.7)
   (set !Goal (187.0 497.0 150.0)) (set !LeavePoint (330.0 660.0 122.0)) (set !TestTimer 52.0)
   (K.Delay 0.95) (set !TriggerUse true) (K.Delay 0.41) (K.ExecuteConsoleCommand "Shot")
   (K.Delay 1.32) (K.ExecuteConsoleCommand "Shot")
   (K.Delay 0.30)
   (if (and @NeighborActive17 @Given (> @NeighborTalk17 0.0) (> @NeighborCool17 0.0))
       (K.PrintString "Test17.Neighbor.Pass" false true)
       (else (K.PrintString "Test17.Neighbor.Fail" false true)))
   (K.ExecuteConsoleCommand "Quit"))
"""


def _caption(line, x=406.0, width=468.0, y=91.0, key=False):
    # Geometry and font are the game's existing interaction caption style.
    code = f"""
    (~self.DrawRect~ (struct :~R~ 0.006 :~G~ 0.009 :~B~ 0.012 :~A~ 0.86)
        (+ margin (* unit {x})) (- sh (* unit {y})) (* unit {width}) (* unit 39.0))
    (~self.DrawRect~ (struct :~R~ 1.0 :~G~ 0.553 :~B~ 0.174 :~A~ 1.0)
        (+ margin (* unit {x})) (- sh (* unit {y})) (* unit 3.0) (* unit 39.0))
"""
    if key:
        code += f"""
    (~self.DrawText~ (~KismetTextLibrary.Conv_TextToString~ (~KismetInputLibrary.Key_GetDisplayName~ @BindE134 false))
        (struct :~R~ 1.0 :~G~ 0.553 :~B~ 0.174 :~A~ 1.0)
        (+ margin (* unit {x + 16.0})) (- sh (* unit {y - 9.0})) "/Game/Logic/RayonText.RayonText" (* unit 0.5) false)
"""
    return code + f"""
    (~self.DrawText~ "{line}" (struct :~R~ 0.977 :~G~ 0.922 :~B~ 0.792 :~A~ 1.0)
        (+ margin (* unit {x + (42.0 if key else 19.0)})) (- sh (* unit {y - 9.0}))
        "/Game/Logic/RayonText.RayonText" (* unit 0.4875) false)
"""


def _dialogue():
    return """
  (bind dialogClock17 (G.GetTimeSeconds))
  (if (and (== @UseMode 0) (not @PedDown) (> dialogClock17 @ThanksUntil))
    (if (== @Focus 8)
      (if (< dialogClock17 @NeighborTalk17)
        (if (> (- @NeighborTalk17 dialogClock17) 2.95)
""" + _caption("Денис   «Здорово, Вить. Как дела?»", 444.0, 392.0) + """
            (else (if @Given
""" + _caption("Виктор   «Яблоко что надо. С кислинкой!»") + """
             (else
""" + _caption("Виктор   «У Гали антоновка. Угостишь?»") + """
             ))))
        (else
""" + _caption("Поговорить с Виктором", 471.0, 338.0, key=True) + """
        )))
    (if (and (== @Focus 0) (< dialogClock17 @NeighborHello17) @NeighborNoticed17)
""" + _caption("Виктор   «Здорово, Денис!»", 481.0, 318.0) + """
    ))
"""


def inject(doc, idle_asset=IDLE, greet_asset=None, take_asset=None, *,
           bp_path="/Game/Logic/BP_MH17", body="Body17", yaw_offset=-90.0,
           sole_z=4.0, qa=True):
    """Patch the 0.16 authored DSL. Optional reaction clips play only on entry."""
    assert "NeighborActor17" not in doc, "Encounter already installed"
    assert re.fullmatch(r"/Game/[A-Za-z0-9_/]+", bp_path)
    assert body.isidentifier()

    def replace_one(marker, replacement):
        nonlocal doc
        marker = _dsl(marker)
        n = doc.count(marker)
        assert n == 1, (n, marker[:100])
        doc = doc.replace(marker, replacement)

    def before(marker, code):
        replace_one(marker, _dsl(code + "\n" + marker))

    def play(asset, loop=False):
        return f'(S.PlayAnimation @NeighborBody17 "{_asset(asset)}" {str(loop).lower()})'

    # Acquire the actor once, never enumerate actors per frame. Only hide the
    # old rig after we have validated both the new actor and its body component.
    before("(set !Ready true)", f"""
 (bind neighborList17 (G.GetAllActorsWithTag "MH17.NPC"))
 (if (== (KismetArrayLibrary.Array_Length neighborList17) 1)
   (set !NeighborActor17 (KismetArrayLibrary.Array_Get neighborList17 0))
   (bind (neighborCast17 neighborOk17) (cast ~{bp_path}~ @NeighborActor17 :!pure true))
   (if neighborOk17
     (set !NeighborBody17 (~{bp_path}.{body}~ neighborCast17))
     (if (K.IsValid @NeighborBody17)
       (set !NeighborHeading17 129.0)
       (set !NeighborActive17 true)
       {play(idle_asset, True)}
       (A.SetActorHiddenInGame @Viktor true)
       (A.SetActorHiddenInGame @NeighborActor17 false)
       (K.PrintString "NPC17.Viktor.Bound" false true)
       (else (A.SetActorHiddenInGame @NeighborActor17 true)))
     (else (A.SetActorHiddenInGame @NeighborActor17 true)))
   (else (K.PrintString "NPC17.Viktor.Missing" false true)))
""")
    if qa:
        before('(if (K.ParseParam (K.GetCommandLine) "RayonVictor16")', _camera_route())

    # Focus 8 was an inert text prompt. Keep focus 7 and the original use path
    # entirely intact. Re-enable conversation after a successful handoff.
    before("(if (and (<= @PumpTime14 0.0) upright134 (or (~PlayerController.WasInputKeyJustPressed~ pc @BindE134) @TriggerUse))", """
 (if (and @NeighborActive17 @Given (== @UseMode 0) (== @Focus 0) (== @ReachKey 0)
          (not @Kit) (not @PedDown) (> now @ThanksUntil)
          (< (M.Vector_Distance pos (368.2 626.0 96.9)) 116.0))
     (set !Focus 8))
""")
    before("(if (and (>= @Focus 5) (<= @Focus 7))", """
 (if (and @NeighborActive17 (== @Focus 8) (== @UseMode 0) (not @PedDown)
          (>= now @NeighborTalk17) (>= now @ThanksUntil))
    (set !NeighborTalk17 (+ now 4.42))
    (set !NeighborHello17 0.0)
    (K.PrintString "NPC17.Viktor.Talk" false true))
""")
    wave_start = wave_finish = take_start = ""
    if greet_asset:
        wave_start = f"""
            (if (not @Given)
              (set !NeighborWaving17 true)
              {play(greet_asset)})
"""
        wave_finish = f"""
     (if @NeighborWaving17
       (if (not (S.IsPlaying @NeighborBody17))
         (set !NeighborWaving17 false)
         {play(idle_asset, True)}))
"""
    if take_asset:
        take_start = f"""
     (if (and (not @NeighborTaking17) (or (== @ReachKey 7) @Given))
        (set !NeighborWaving17 false)
        (set !NeighborTaking17 true)
        {play(take_asset)}
        (K.PrintString "NPC17.Viktor.Take" false true))
"""
    # Trace only in the interaction envelope. The existing pedestrian collider
    # has a 23.5 x 29 cm half-extent. Trim the ends to miss it and the player.
    # A close approach is audible from behind. More distant contacts must
    # enter the view cone. Keep tracking briefly through small occlusions.
    before("(bind nearBuyer (or", f"""
 (if @NeighborActive17
   (bind neighborRange17 (M.Vector_Distance pos peerOrigin))
   (bind neighborClose17 (< neighborRange17 390.0))
   (if (and neighborClose17 (== @UseMode 0) (not @PedDown) (not @NavOpen)
            (< (M.Abs (- zz 96.85)) 83.0))
     (bind neighborDir17 (M.GetDirectionUnitVector peerOrigin pos))
     (bind eyeNPC17 (+ peerOrigin (0.0 0.0 66.0)))
     (bind eyeDenis17 (+ pos (0.0 0.0 65.0)))
     (bind (sightHit17 blocked17) (K.LineTraceSingle
          :~Start~ (+ eyeNPC17 (* neighborDir17 42.0))
          :~End~ (- eyeDenis17 (* neighborDir17 41.0))
          :~TraceChannel~ "TraceTypeQuery1" :~bTraceComplex~ false :~DrawDebugType~ "None" :~bIgnoreSelf~ true))
     (bind (viewRoll17 viewPitch17 viewYaw17) (M.BreakRotator (M.FindLookAtRotation peerOrigin pos)))
     (bind relative17 (M.NormalizeAxis (- viewYaw17 @NeighborHeading17)))
     (if (and (or (not blocked17) (< neighborRange17 92.0))
              (or (< (M.Abs relative17) 112.0) (< neighborRange17 182.0)))
        (set !NeighborSeen17 now)
        (bind maxStepNPC17 (* dt (M.SelectFloat 186.0 108.0 (< neighborRange17 135.0))))
        (if (> (M.Abs relative17) 3.5)
           (set !NeighborHeading17 (M.NormalizeAxis
             (+ @NeighborHeading17 (M.FClamp (* relative17 (* 6.35 dt)) (* -1.0 maxStepNPC17) maxStepNPC17)))))
        (if (not @NeighborNoticed17)
           (set !NeighborNoticed17 true)
           (set !NeighborSince17 now))
        (if (and (not @NeighborGreeted17) (< neighborRange17 260.0) (> now @NeighborCool17)
                 (> (- now @NeighborSince17) 0.24) (< (M.Abs relative17) 40.0)
                 (== @ReachKey 0) (> now @NeighborTalk17) (> now @ThanksUntil))
           (set !NeighborGreeted17 true)
           (set !NeighborCool17 (+ now 18.0))
           (set !NeighborHello17 (+ now 2.38))
           (K.PrintString "NPC17.Viktor.Hello" false true)
           {wave_start}
        )))
   (if (or @PedDown (not neighborClose17) (> (- now @NeighborSeen17) 0.61))
      (if @NeighborNoticed17
        (set !NeighborNoticed17 false)
        (set !NeighborGreeted17 false)
        (set !NeighborHello17 0.0)
        (set !NeighborCool17 (M.FMax @NeighborCool17 (+ now 1.8))))
      (bind relax17 (M.NormalizeAxis (- 129.0 @NeighborHeading17)))
      (if (< (M.Abs relax17) 0.25)
         (set !NeighborHeading17 129.0)
         (else (set !NeighborHeading17 (M.NormalizeAxis
                (+ @NeighborHeading17 (M.FClamp (* 3.3 dt relax17) (* -65.0 dt) (* 65.0 dt))))))))
   (if (or neighborClose17 @PedDown (> (M.Abs (- @NeighborHeading17 129.0)) 0.01))
      (bind npcFloor17 (+ peerOrigin (M.MakeVector 0.0 0.0 (+ {float(sole_z)-96.85:.3f} (* 45.0 @PedStagger)))))
      (A.K2_SetActorLocationAndRotation @NeighborActor17 npcFloor17
          (M.MakeRotator (* 15.0 @PedStagger) (* -6.0 @PedStagger) (+ @NeighborHeading17 {float(yaw_offset):.3f})) false true))
   {wave_finish}
   {take_start}
 )
""")
    # Account for the MetaHuman hand in both the incoming transfer and the
    # final apple location, without touching the old contact solver or saves.
    if take_asset:
        replace_one("(bind receiving (+ takeGrip (0.0 0.0 4.31)))", _dsl("""
 (if (and @NeighborActive17 @NeighborTaking17)
    (set !NeighborPalm17 (M.TransformLocation (C.GetSocketTransform @NeighborBody17 "hand_r") (-8.0 5.5 0.0)))
    (else (set !NeighborPalm17 (+ takeGrip (0.0 0.0 4.31)))))
 (bind receiving @NeighborPalm17)
"""))

    old_caption = [line for line in doc.splitlines() if "Яблочком угостишь?" in line]
    assert len(old_caption) == 1 and _dsl("(if (== @Focus 8)") in old_caption[0]
    doc = doc.replace(old_caption[0], _dsl("(if @NeighborActive17\n" + _dialogue()
                      + "\n (else\n") + old_caption[0] + "\n ))")
    return doc


def validate(doc):
    """Reject structural errors before asking UE to import a large graph."""
    assert len(doc.split("(event ")) == 4
    assert _dsl("neighborCast17 neighborOk17") in doc and chr(96) + "self.pure" + chr(96) not in doc
    for event in doc.split("(event ")[1:]:
        forms = re.sub(r'"(?:[^"\\]|\\.)*"', '""', event)
        assert forms.count("(") + 1 == forms.count(")"), event[:85]
        names = []
        for a, b in re.findall(r"\(bind (?:\(([^)]+)\)|(\w+))", forms):
            names.extend((a or b).split())
        assert len(set(names)) == len(names), sorted(n for n in set(names) if names.count(n) > 1)
    for marker in ("NPC17.Viktor.Bound", "NPC17.Viktor.Hello", "NPC17.Viktor.Talk",
                   "Fruit.Given", "Sale.Apple3", "Car.Pedestrian", "StoryGiven"):
        assert marker in doc, marker


if __name__ == "__main__":
    source = Path(__file__).resolve().parents[1] / "lab16/Rayon1992/SourceArt/Block16.dsl"
    initial = source.read_text(encoding="utf-8-sig")
    for greeting, handoff in ((None, None), (GREET, None), (GREET, TAKE)):
        result = inject(initial, greet_asset=greeting, take_asset=handoff)
        validate(result)
        print("NPC17 graph", len(result), "greet", bool(greeting), "take", bool(handoff))
