"""Re-export the evaluated joinery with service feeds routed under the eaves."""
from pathlib import Path
src=Path(__file__).parent.parent/'homes17f'/'gen.py'
s=src.read_text(encoding="utf-8-sig")
for before,after in [('feed(m,width,3.126,6.2)','feed(m,width,H-.204,6.2)'),('feed(m,width,3.257,6.24)','feed(m,width,H-.184,6.24)'),("Mesh('Joinery17F_'","Mesh('Joinery17G_'"),("bpy.ops.wm.save_as_mainfile(filepath=str(out/'Joinery17F.blend'))","pass")]:
    assert s.count(before)==1,before
    s=s.replace(before,after)
exec(compile(s,str(src),'exec'),globals())
