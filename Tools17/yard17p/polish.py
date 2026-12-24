"""Second pass after Win64 captures, 17P. DSL input is the saved first pass."""
from pathlib import Path
import runpy,re
emit=runpy.run_path(str(Path(__file__).with_name('patch.py')))['emit']
def patch(s):
    if '17P.FM.Queued' in s:return s
    def change(a,b,count=1):
        nonlocal s
        assert s.count(a)==count,(a,s.count(a))
        s=s.replace(a,b)
    # Allow the current gear movement to complete. Latch a radio gesture during
    # a shift and perform it as soon as the shifter has been released.
    block=s[s.index('           (if (and (> (`self.ShiftEnd17P`)'):s.index('           (if (and (<= (`self.ShiftEnd17P`)')]
    assert '17P.Shift.Done' in block
    change(block,'')
    a=emit('(bind radio17P (> $PressFM14 now))')
    change(a,block.strip()+emit("""
       (if (not driving17) (set :=QueueFM17P false))
       (if (and driving17 (> $PressFM14 now) (> #ShiftEnd17P now))
           (set :=QueueFM17P true) (set !PressFM14 0.0)
           (K.PrintString "17P.FM.Queued" false true))
       (if (and #QueueFM17P (<= #ShiftEnd17P 0.0))
           (set :=QueueFM17P false) (set !PressFM14 (+ now 0.55))
           (K.PrintString "17P.FM.Resume" false true))
       """)+a)
    change(emit('(if (and radio17P (> #ShiftEnd17P 0.0)) (set :=Slot17P #NextSlot17P))'),'')
    change(emit('(set !LookSide 29.0)\n           (set !LookUp -22.0)'),emit('(set !LookSide 32.0)\n           (set !LookUp -33.0)'))
    # Avoid real bins and railings found in the actor export. Do not cut
    # diagonally across the back on a sideways approach.
    change(emit('(bind edgeP (* sideAxisP (M.SelectFloat -172.0 172.0 (< syP 0.0))))'),emit("""(bind freeSideP (M.SelectFloat -153.0 153.0 (< syP 0.0)))
          (bind offsetP (M.SelectFloat 202.0 (M.SelectFloat -152.0 (M.SelectFloat 155.0 (M.SelectFloat -212.0 freeSideP (== $BenchId 7)) (== $BenchId 8)) (or (== $BenchId 3) (== $BenchId 9) (== $BenchId 10))) (== $BenchId 1)))
          (bind edgeP (* sideAxisP offsetP))"""))
    change(emit('(* forwardP (M.FMin -62.0 sxP))'),emit('(* forwardP (M.FMin -65.0 sxP))'))
    for a,b,n in [('503.0 -1668.0 251.0','568.0 142.0 286.0',2),('728.0 -1605.0 65.0','752.0 267.0 62.0',2),('730.0 -1605.0 98.0','753.0 265.0 98.0',1),('843.0 -1605.0 98.0','742.0 121.0 98.0',1),('-2701.0 16985.0 229.0','-2850.0 16791.0 313.0',1),('-2477.0 17300.0 180.0','-2506.0 17300.0 267.0',1)]:
        change(a,b,n)
    # Keep the original close shot and allow the completed handoff to settle.
    change('(if (> QA17C 7.1)',emit('''(if (and (== #ReelPhase17 5) (> QA17C 7.65))
       (set :=ReelPhase17 6)
       (set !Goal (80.0 436.0 205.0)) (set !LeavePoint (391.0 601.0 119.0))
       (A.K2_SetActorLocationAndRotation pawn (264.0 433.0 96.0) (M.MakeRotator 0.0 0.0 51.0) false true))
     (if (and (> QA17C 7.65) (> now #NextFrame17C)) (set :=NextFrame17C (+ now 0.27)) (K.ExecuteConsoleCommand "Shot"))
     (if (> QA17C 11.35))''')[:-1])
    return re.sub(r'[ \t]+(?=\r?\n)','',s)
def run(driver):
    import unreal as u
    B=u.BlueprintEditorLibrary
    if 'QueueFM17P' not in set(map(str,B.list_member_variable_names(driver))):
        assert B.add_member_variable(driver,'QueueFM17P',B.get_basic_type_by_name('bool'))
    M=u.MaterialEditingLibrary
    E=u.EditorAssetLibrary
    for name in ('Hedge','Stick'):
        mat=E.load_asset('/Game/Surface/M_Flora16'+name)
        root=M.get_material_property_input_node(mat,u.MaterialProperty.MP_WORLD_POSITION_OFFSET)
        shader=root.get_editor_property('code')
        assert 'Yard17P' in shader
        # A horizontal angle per plant. No expanding radial vector on individual vertices.
        shader=shader.replace('float2 away=side*16.5+local*.116;', 'float2 away=side*18.5;')
        shader=shader.replace('float2 local=p.xy-runner.xy;', 'float2 local=rel;')
        shader=shader.replace('dot(local,local)/7225.', 'dot(local,local)/14400.')
        shader=shader.replace('float h=saturate((p.z-4.0)/76.);','float h=saturate((p.z-4.0)/max(anchor.z*1.93,54.));')
        mat.modify();root.modify();root.set_editor_property('code',shader)
        assert E.save_loaded_asset(mat,False)
if __name__=='__main__':
    s=(Path(__file__).resolve().parents[1]/'baseline17p/YardDriver17.dsl').read_text('utf-8-sig')
    s=patch(s);assert s.count('(')==s.count(')') and s==patch(s)
    print(len(s))
