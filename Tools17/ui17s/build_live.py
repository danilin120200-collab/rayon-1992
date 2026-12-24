"""Copy a complete 17S Blueprint project, import only its HUD and cook Win64."""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from live import BASE, digest, prepare, require, summary
from build import _invoke, safe_item
import qa_live
import report_live

PROJECT = 'Rayon1992.uproject'
HUD = 'SourceArt/Block16.dsl'
ENGINE = Path(os.environ.get('RAYON_UE_ENGINE', r'D:\Epic Games\UE_5.9\Engine'))
DEFAULT = Path.home() / 'Documents/Codex/2026-12-20/new-chat-2/lab17/Rayon1992'
FOLDERS = ('Config', 'Content', 'Plugins', 'Build', 'SourceArt', 'Platforms', 'Shaders', 'Localization')
IGNORED = {'.git', '.svn', 'intermediate', 'deriveddatacache', 'saved', '__pycache__', '.vs'}
EDITOR = 'Binaries/Win64/UnrealEditor-Cmd.exe'
RUNUAT = 'Build/BatchFiles/RunUAT.bat'
ESSENTIAL = ('Logic/BP_BlockHUD.uasset', 'Logic/BP_YardOptions.uasset', 'Logic/RayonText.uasset',
             'Street/Block.umap', 'Sound/SMX_Preferences17S.uasset', 'Sound/Radio135.uasset',
             *('Surface/Maps/' + name + '.uasset' for name in (
                 'Garages17S', 'Pause17S', 'T_Atlas17S_Plan', 'T_Atlas17S_Frame',
                 'T_Atlas17S_Marks', *(f'Settings17S{i}' for i in range(8)))))


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', 'utf8')


def source_path(path):
    if path.name.casefold() == PROJECT.casefold():
        path = path.parent
    if (path / 'lab17/Rayon1992' / PROJECT).is_file():
        path = path / 'lab17/Rayon1992'
    return path.resolve()


def inspect_project(src):
    for rel in (PROJECT, HUD, 'Config/DefaultEngine.ini'):
        path = src / rel
        require(path.is_file(), f'Missing {path}. Drag the correct .uproject onto the build script.')
        safe_item(path.parent)
        safe_item(path)
    body = (src / HUD).read_text('utf-8-sig')
    require(digest(body) == BASE, 'Block16.dsl has changed. Build stopped to preserve local edits.')
    descriptor = json.loads((src / PROJECT).read_text('utf-8-sig'))
    require(not descriptor.get('Modules') and not any((src / 'Source').glob('*.Target.cs')),
            'This build requires the 17S Blueprint project. Native modules need their own target.')
    tools = {p['Name'] for p in descriptor.get('Plugins', []) if p.get('Enabled')}
    require({'BlueprintToolsets', 'PythonScriptPlugin', 'EditorScriptingUtilities'} <= tools,
            'Missing editor plugins required to import Block16.dsl')
    missing = [n for n in ESSENTIAL if not (src / 'Content' / n).is_file()]
    require(not missing, 'Missing content in the local 17S project: ' + ', '.join(missing))
    return body


def staged_files(src):
    yield Path(PROJECT)
    for name in FOLDERS:
        tree = src / name
        if not tree.is_dir():
            continue
        safe_item(tree)
        def fail(exc):
            raise exc
        for path, folders, files in os.walk(tree, onerror=fail):
            folders[:] = [f for f in folders if f.casefold() not in IGNORED]
            for item in folders + files:
                safe_item(Path(path) / item)
            for item in files:
                original = Path(path) / item
                if original.suffix.lower() in ('.uasset', '.umap', '.ubulk', '.uexp') and original.stat().st_size < 1024:
                    require(not original.read_bytes().startswith(b'version https://git-lfs.github.com/spec/'),
                            f'Unresolved Git LFS pointer at {original}')
                require(original.is_file(), f'Unexpected file {original}')
                yield original.relative_to(src)


def stage(src, out, profile):
    src, out = src.resolve(), out.resolve()
    require(not out.exists() and not out.is_relative_to(src) and not src.is_relative_to(out),
            'Choose a new directory outside the authoring project')
    original = inspect_project(src)
    candidate = original if profile == 'baseline' else prepare(original, profile)
    files = list(staged_files(src))
    size = sum((src / f).stat().st_size for f in files)
    out.parent.mkdir(parents=True, exist_ok=True)
    require(shutil.disk_usage(out.parent).free > size + 8 * 1024 * 1024,
            'Insufficient space even for the separate copy')
    out.mkdir(exist_ok=False)
    print(f'Copying {len(files)} files ({size / 2**30:.2f} GiB) into {out}', flush=True)
    copy = out / 'Rayon1992'
    for f in files:
        dest = copy / f
        dest.parent.mkdir(parents=True, exist_ok=True)
        if f == Path(HUD):
            dest.write_bytes(candidate.encode())
        else:
            shutil.copyfile(src / f, dest)
    require((src / HUD).read_text('utf-8-sig') == original, '17S graph changed during copy')
    (out / 'before.dsl').write_bytes(original.encode())
    report = dict(profile=profile, base=summary(original), candidate=summary(candidate),
                  files=len(files), bytes_copied=size)
    write_json(out / 'plan.json', report)
    return report


def commands(engine, out):
    project = out / 'Rayon1992' / PROJECT
    edit = [engine / EDITOR, project, '-run=pythonscript', '-script=' + str(HERE / 'editor_live.py'),
            '-userdir=' + str(out / 'editor-user'), '-NullRHI', '-NoLiveCoding', '-NoPythonPipInstall',
            '-unattended', '-nop4', '-NoSteam', '-nosplash', '-stdout', '-FullStdOutLogOutput',
            '-abslog=' + str(out / 'editor.log')]
    cook = [engine / RUNUAT, 'BuildCookRun', '-project=' + str(project), '-platform=Win64',
            '-clientconfig=Development', '-installed', '-skipbuild', '-skipbuildeditor',
            '-nocompileeditor', '-cook', '-map=/Game/Street/Block', '-stage', '-pak', '-compressed',
            '-package', '-archive', '-archivedirectory=' + str(out / 'archive'), '-prereqs',
            '-nodebuginfo', '-nop4', '-unattended', '-utf8output']
    return edit, cook


def checked(out, plan):
    result = out / 'imported.json'
    require(result.is_file(), 'No verified Blueprint import. See editor.log and compiler.txt.')
    status = json.loads(result.read_text('utf8'))
    require(status.get('verified') is True and status.get('profile') == plan['profile'] and
            status.get('source') == plan['candidate']['sha256'], 'Unexpected import receipt')
    log = (out / 'editor.log').read_text('utf-8-sig', errors='replace')
    errors = re.findall(r'(?im)^.*(?:Log\w+:\s*(?:Error|Fatal):|Blueprint compile failed|Traceback \(most recent call last\)).*$', log)
    require(not errors, 'Editor error, inspect editor.log: ' + '\n'.join(errors[:4]))


def verify_runs(out, profile, save):
    runs = [('timing', 'qa_live.py', '--case', 'bench', '--repeat', '3')]
    if save:
        runs.append(('load', 'qa_live.py', '--case', 'bench', '--repeat', '3', '--save', str(save)))
    runs.append(('insights', 'qa_live.py', '--case', 'bench', '--trace'))
    if profile != 'baseline':
        runs += [(key, 'qa_live.py', '--case', key) for key in ('panels', 'atlas', 'prefs', 'flow', 'movie')]
    if profile == 'qa':
        runs.append(('fps', 'fps_live.py'))
    summary = {}
    code = 0
    for name, script, *extra in runs:
        print('Checking', name, flush=True)
        result = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-E', '-s', str(HERE / script),
                                 str(out / 'archive'), str(out / name), *extra], cwd=out)
        summary[name] = result.returncode
        write_json(out / 'checks.json', summary)
        if result.returncode not in (0, 2):
            return 1
        code = max(code, result.returncode)
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path, nargs='?', default=DEFAULT)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--engine', type=Path, default=ENGINE)
    parser.add_argument('--profile', choices=('player', 'qa', 'baseline'), default='player')
    parser.add_argument('--action', choices=('stage', 'import', 'cook', 'test'), default='test')
    parser.add_argument('--save', type=Path, help='Optional copy of a slot for timing')
    args = parser.parse_args()
    src = source_path(args.project)
    engine = args.engine.resolve()
    if args.save:
        require(args.save.is_file() and re.fullmatch(r'RayonSlot[0-5]\.sav', args.save.name, re.I),
                'Provide a RayonSlot0..5.sav')
        args.save = args.save.resolve()
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    out = (args.out or src.parent / ('UI17S_' + args.profile + '_' + stamp)).resolve()
    print('Output:', out, flush=True)
    if args.action != 'stage':
        require(sys.platform == 'win32' and (engine / EDITOR).is_file(), 'UE 5.9 Win64 is required')
        if args.action != 'import':
            require((engine / RUNUAT).is_file(), f'Missing {engine / RUNUAT}')
    plan = stage(src, out, args.profile)
    if args.action == 'stage':
        return 0
    try:
        return execute(args, plan, engine, src, out)
    finally:
        try:
            report_live.produce(out)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            print('Diagnostic archive unavailable:', exc, file=sys.stderr)


def execute(args, plan, engine, src, out):
    edit, cook = commands(engine, out)
    env = dict(os.environ, R17S_BUILD_ROOT=str(out), R17S_SOURCE=str(src))
    if args.profile != 'baseline':
        _invoke('import', edit, out, env)
        checked(out, plan)
    if args.action == 'import':
        return 0
    _invoke('cook', cook, out, os.environ.copy())
    exe, _ = qa_live.package(out / 'archive')
    print('Win64:', exe, flush=True)
    if args.profile == 'player':
        packages = list((out / 'archive/Windows/Rayon1992/Content/Paks').glob('*.pak'))
        if len(packages) == 1:
            write_json(out / 'pak.json', dict(
                pak_sha256=qa_live.qa.sha256(packages[0]), source=plan['candidate']['sha256']))
        else:
            print('Multiple or missing PAKs. Portable integration is disabled.', flush=True)
    if args.action == 'test':
        return verify_runs(out, args.profile, args.save)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        sys.exit(str(exc))
