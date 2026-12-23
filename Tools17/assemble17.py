from pathlib import Path
import unreal as u, traceback, time, sys
project=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
src=project/'SourceArt'
scratch=project.parent.parent/'work'
sys.path.insert(0,str(scratch))
sys.path.insert(0,str(src))
ns={'u':u,'project':project,'scratch':scratch,'src':src,'Path':Path}
stamp=''
start=time.time()
with (scratch/'studio17.txt').open('w',encoding='utf-8',buffering=1) as log:
 def say(*a):print(*a,file=log,flush=True)
 ns['say']=say
 ns['print']=say
 say('Builder started')
 while time.time()-start<14400:
    time.sleep(.28)
    ticket=scratch/'order17.txt'
    if not ticket.is_file():continue
    try:code=ticket.read_text(encoding="utf-8-sig").strip()
    except OSError:continue
    if not code or stamp==code:continue
    if code=='stop':break
    stamp=code
    say('RUN',code)
    try:
        for unit in code.split()[1:]:
            assert unit.isidentifier()
            file=(src if (src/(unit+'.py')).exists() else scratch)/(unit+'.py')
            ns['__file__']=str(file)
            exec(compile(file.read_text(encoding='utf-8-sig'),str(file),'exec'),ns)
        say('OK',code)
    except BaseException:traceback.print_exc(file=log);log.flush()
 say('Builder stopped')
