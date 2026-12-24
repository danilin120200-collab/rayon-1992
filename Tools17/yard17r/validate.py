from pathlib import Path
import runpy
where=Path(__file__).resolve().parent
art=where.parents[1]/'lab17/Rayon1992/SourceArt'
def validate():
    h,d=[(art/(file+'.dsl')).read_text('utf8')for file in ('Block16','YardDriver17')]
    if '17R.Side.Transfer' not in h:h,d=runpy.run_path(str(where/'patch.py'))['apply'](h,d)
    for s in (h,d):
        level=0
        for line in s.splitlines():
            level+=line.count('(')-line.count(')')
            assert level>=0,line
        assert level==0
    assert h.index('17R.Side.Transfer')<h.index('(bind kneeStart ')
    assert 'A17_CrossRailR' in d and '17R.Descend.Begin' in d
    assert '0.0 0.0 81.0' in h
    print('17R yard DSL OK',len(h),len(d))
if __name__=='__main__': validate()
