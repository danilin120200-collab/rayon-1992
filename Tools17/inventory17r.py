"""17R active additions. Run after the editor has saved both graphs and Block."""
from pathlib import Path
import json
import re

WORK=Path(__file__).resolve().parent
LAB=WORK.parent/'lab17'
CONTENT='Rayon1992/Content/'
CLIPS=('LockerTakeR','LockerStoreR','GloveRopesR','GlovePartnerR','CrossRailR',
       'DriverR','RadioR','HornR','ShiftR','BoardLeftR','BoardRightR')
ACTORS=('Bundle17R','Plate17R','Hook17R','Stairwell13417R','FlatReturn13317R',
        'DoorStops13417R','WorkshopDressing17R','Nina17R','VektorOffice17R')

def additions():
    meshes=set(ACTORS)
    meshes.update('Linen17R_'+str(n) for n in range(16))
    meshes.update('Nail17R_'+digit+'_03_'+side for side in ('l','r')
                  for digit in ('thumb','index','middle','ring','pinky'))
    paths={'Courtyard/SM_'+name+'.uasset' for name in meshes}
    paths.update('Motion17/A17_'+name+'.uasset' for name in CLIPS)
    paths.update('Cast/Wardrobe17/MI_Ivan17R_'+part+'.uasset' for part in ('Top','Leg'))
    paths.update(('Logic/BP_BlockHUD.uasset','Logic/BP_YardDriver17.uasset',
                  'Street/Block.umap','Surface/M_Nail17R.uasset'))
    return {CONTENT+p for p in paths}

def main():
    if not (WORK/'detail17r.json').is_file():
        raise RuntimeError('Run the final 17R scene verification before creating the manifest')
    log=(WORK/'polish17r.log').read_text('utf-8-sig')
    if 'COMPLETE' not in log.splitlines():
        raise RuntimeError('No completed UE 17R transaction in polish17r.log')
    scripts=[(LAB/'Rayon1992/SourceArt'/(k+'.dsl')).read_text('utf-8-sig')
             for k in ('Block16','YardDriver17')]
    combined='\n'.join(scripts)
    assert '17R.Hook17R.Bound' in combined and '17R.PartnerCollider17R.Bound' in combined
    assert not re.search('Viktor|Antonovka|яблок|MH17[.]NPC|Денис|Denis',combined,re.I)
    assert all('/A17_'+k+'.A17_'+k in combined for k in CLIPS)
    district=json.loads((WORK/'district17r/installed.json').read_text('utf8'))
    assert {'MH17_NPC','Viktor','Antonovka_stall','Collision_199'}<=set(district['retired'])
    files=additions()
    # Read the active graph, never a timestamp-based diff from a prior attempt.
    files.update(CONTENT+p+'.uasset' for p in re.findall(r'"/Game/(Motion17/(?:A17|BS)_\w+)\.',combined))
    missing=sorted(p for p in files if not (LAB/p).is_file() or not (LAB/p).stat().st_size)
    if missing:
        raise FileNotFoundError('Active 17R package(s) absent: '+', '.join(missing))
    dest=WORK/'changes17r.txt'
    dest.write_text('\n'.join(sorted(files))+'\n','utf8')
    print(len(files),'active packages for 17R',dest)

if __name__=='__main__':
    main()
