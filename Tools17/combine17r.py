from pathlib import Path
import runpy,re
def assemble(scratch):
    base=scratch/'baseline17r'
    h,d=[(base/(name+'.dsl')).read_text('utf-8-sig') for name in ['Block16','YardDriver17']]
    for mod in ['district17r','gym17r','vaz17r','yard17r']:
        tool=runpy.run_path(str(scratch/mod/'patch.py'))
        h,d=tool['apply'](h,d)
    h,d=runpy.run_path(str(scratch/'district17r/patch.py'))['names'](h,d)
    for s,k in ((h,'Hud'),(d,'Driver')):
        assert s.count('(')==s.count(')')
    print('ASSEMBLED',len(h),len(d))
    return h,d
if __name__=='__main__':
    scratch=Path(__file__).resolve().parent
    for k,s in zip(('Hud','Driver'),assemble(scratch)):
        (scratch/('combined17r'+k+'.dsl')).write_text(s,encoding='utf8',newline='\n')
