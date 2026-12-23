from pathlib import Path
import unreal as u
project=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
src=project/'SourceArt'
scratch=project.parent.parent/'work'
assert project.parent.name=='lab17'
with (scratch/'finish17j.log').open('w',encoding='utf8',buffering=1) as stream:
    def report(*args):
        print(*args,file=stream,flush=True)
    file=scratch/'cast17i/paired.py'
    exec(compile(file.read_text('utf8'),str(file),'exec'),dict(__name__='ue',__file__=str(file),u=u,scratch=scratch,print=report))
    report('17J paired clips verified')
