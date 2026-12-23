from pathlib import Path
import runpy,re
root=Path(__file__).resolve().parent
folders=['denis17p','plant17p','vaz17p','yard17p']
def assemble(initial,driver=None,partial=False):
    s=initial
    for folder in folders:
        f=root/folder/'patch.py'
        if partial and not f.exists():continue
        units=runpy.run_path(str(f),run_name='art17p')
        if driver:
            units.get('install_fields',lambda x:None)(driver)
            units.get('fractures',lambda x:None)(driver)
        if partial and 'patch' not in units:continue
        s=units['patch'](s)
        assert s.count('(')==s.count(')'),folder
        print('Applied',folder,len(s))
    return re.sub(r"[ \t]+(?=\r?\n)","",s)
if __name__=='__main__':
    import sys
    s=assemble((root/'start17p/YardDriver17.dsl').read_text('utf-8-sig'),partial='-partial' in sys.argv)
    (root/'pre17p.dsl').write_text(s,'utf8')
    print(len(s),'characters')
