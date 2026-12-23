"""Blueprint patch: keep one animated Hero mesh, exchange only its follower garment.
At runtime BP_BlockHUD owns the Kit bit, including the save/restore and locker clocks.
No tick actor scans or skeletal component recreation. Assumes install.py ran first.
"""
from pathlib import Path
import re
FOLDER='/Game/Cast/Wardrobe17/'
SPORT='SK_Courtyard17H'
STREET='SK_Training17I'
DEFAULTS=['MI_Track_'+name+'17' for name in 'Jacket Trouser Ivory Rib Panel Metal Shoe Rubber Midsole'.split()]
TRAINING=['MI_Denis17N_Top','MI_Denis17N_Leg']+DEFAULTS[2:5]+DEFAULTS[6:]
FINGERS=[f'{finger}_01_{side}' for side in 'lr' for finger in ('index','middle','ring','pinky','thumb')]

def install_fields(driver):
    import unreal as u
    bp=u.BlueprintEditorLibrary
    fields={str(n) for n in bp.list_member_variable_names(driver)}
    refs={'RingOutfit17N':u.SkeletalMeshComponent,'LaceL17N':u.Actor,'LaceR17N':u.Actor}
    for key in ['KitWorn17N','Laced17N']+list(refs):
        if key in fields: continue
        pin=bp.get_object_reference_type(refs[key]) if key in refs else bp.get_basic_type_by_name('bool')
        assert bp.add_member_variable(driver,key,pin),key

def _asset(name):
    return '"'+FOLDER+name+'.'+name+'"'

def _swap(mesh,materials,mode):
    # The street mesh has a metal zipper slot before the shoes. Clear all three
    # shoe overrides explicitly on return or the zipper and soles trade materials.
    c='(`self.RingOutfit17N`)'
    code=[f'(`SkinnedMeshComponent.SetSkinnedAssetAndUpdate` {c} {_asset(mesh)} true)']
    for i,mat in enumerate(materials):
        code.append(f'(`PrimitiveComponent.SetMaterial` {c} {i} {_asset(mat)})')
    code+= [f'(`SkinnedMeshComponent.SetLeaderPoseComponent` {c} (`self.HeroMesh17`) true false)',
            f'(`KismetSystemLibrary.PrintString` "17N.Kit.{mode}" false true)']
    return '\n           '.join(code)

def _fingers(worn):
    # Keep the hand/socket transform intact; park just the finger chains inside
    # the leather during ordinary locomotion as well as dedicated boxing poses.
    f='HideBoneByName' if worn else 'UnHideBoneByName'
    arg=' "PBO_None"' if worn else ''
    return '\n            '.join(f'(`SkinnedMeshComponent.{f}` (`self.HeroMesh17`) "{name}"{arg})' for name in FINGERS)

def _bind():
    result='''     (set `self.RingOutfit17N` (`/Game/Logic/BP_MH17.Outfit17` hero17cast))
'''
    for side in 'LR':
        tag=f'Glove17N_{side}'
        slot=f'Lace{side}17N'
        result+=f'''     (bind list{slot} (`GameplayStatics.GetAllActorsWithTag` "{tag}"))
     (if (== (KismetArrayLibrary.Array_Length list{slot}) 1)
        (bind object{slot} (KismetArrayLibrary.Array_Get list{slot} 0))
        (if (`Actor.K2_AttachToComponent` object{slot} (`self.HeroMesh17`) "hand_{side.lower()}" "SnapToTarget" "SnapToTarget" "SnapToTarget" false)
           (set `self.{slot}` object{slot})
           (`KismetSystemLibrary.PrintString` "17N.{tag}.Bound" false true)))
'''
    return result

def _change():
    return f'''       (bind kit17n (`/Game/Logic/BP_BlockHUD.Kit` session))
       (bind locker17n (`/Game/Logic/BP_BlockHUD.Changing` session))
       (if (and locker17n (`KismetSystemLibrary.IsValid` (`/Game/Logic/BP_BlockHUD.LockerPair133` session)))
          (`Actor.SetActorHiddenInGame` (`/Game/Logic/BP_BlockHUD.LockerPair133` session) true))
       (if (and (!= kit17n (`self.KitWorn17N`)) (`KismetSystemLibrary.IsValid` (`self.RingOutfit17N`)))
          (set `self.KitWorn17N` kit17n)
          (if kit17n
           {_swap(SPORT,TRAINING,'Boxing')}
           (else
           {_swap(STREET,DEFAULTS,'Street')})))
       (bind needGloves17n (and kit17n (or (not locker17n) (>= (`/Game/Logic/BP_BlockHUD.DressTime` session) 2.45)) (or (not (`/Game/Logic/BP_BlockHUD.TightCam` session)) (`self.Reel17`) (`/Game/Logic/BP_BlockHUD.Practice` session) (`/Game/Logic/BP_BlockHUD.Threading` session))))
       (if (and (!= needGloves17n (`self.Laced17N`)) (`KismetSystemLibrary.IsValid` (`self.LaceL17N`)) (`KismetSystemLibrary.IsValid` (`self.LaceR17N`)))
          (set `self.Laced17N` needGloves17n)
          (`Actor.SetActorHiddenInGame` (`self.LaceL17N`) (not needGloves17n))
          (`Actor.SetActorHiddenInGame` (`self.LaceR17N`) (not needGloves17n))
          (if needGloves17n
            {_fingers(True)}
            (`KismetSystemLibrary.PrintString` "17N.Gloves.On" false true)
            (else
            {_fingers(False)}
            (`KismetSystemLibrary.PrintString` "17N.Gloves.Off" false true))))
'''

def patch(s):
    if '17N.Kit.Boxing' in s:
        validate(s)
        return s
    for marker,part in [('     (set `self.HeroFace17` (`/Game/Logic/BP_MH17.Face17` hero17cast))',_bind()),
                        ('       (bind velocity17 ',_change())]:
        assert s.count(marker)==1,marker
        assert part.count('(')==part.count(')')
        s=s.replace(marker,part+marker,1)
    validate(s)
    return s

def validate(s):
    for key in ['17N.Glove17N_L.Bound','17N.Glove17N_R.Bound','17N.Gloves.On','17N.Gloves.Off','17N.Kit.Boxing','17N.Kit.Street']:
        assert s.count(key)==1,key
    for key in [SPORT,STREET,'MI_Denis17N_Top','MI_Denis17N_Leg']:
        assert FOLDER+key+'.'+key in s,key
    for key in ('HideBoneByName','UnHideBoneByName'):
        assert s.count('SkinnedMeshComponent.'+key)>=len(FINGERS),key

if __name__=='__main__':
    source=Path(__file__).resolve().parents[2]/'lab17/Rayon1992/SourceArt/YardDriver17.dsl'
    text=source.read_text('utf-8-sig')
    modified=patch(text)
    assert modified==patch(modified)
    print('17N Kit changes:',len(modified)-len(text),'bytes.')
