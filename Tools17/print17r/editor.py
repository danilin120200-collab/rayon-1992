"""Loaded-world delta. The caller owns saving Block. No camera or collision edits."""
from pathlib import Path
import json,runpy

HERE=Path(__file__).resolve().parent

def assets(u,E):
    """Update only the two existing actors, preserving their slots and collision."""
    meta=json.loads((HERE/'assets.json').read_text('utf8'))
    assert set(meta)=={'VektorOffice17R','Nina17R'}
    assert {v['base'] for v in meta.values()}=={'SM_VektorOffice17Q','SM_Nina17Q'}
    assert {v['label'] for v in meta.values()}=={'WorksGate133','Cashier15'}
    importer=runpy.run_path(str(HERE.parent/'plant17q'/'editor.py'),run_name='art17r')['assets']
    importer.__globals__['here']=HERE
    report=importer(u,E)
    for name,row in meta.items():
        assert report[row['label']]['mesh']=='/Game/Courtyard/SM_'+name+'.SM_'+name
    (HERE/'installed.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n','utf8')
    return report

def run():
    import unreal as u
    assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name()=='/Game/Street/Block.Block'
    return assets(u,u.EditorAssetLibrary)
