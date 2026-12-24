"""Build the native Win64 menu from a *copy* of a complete local 17R project."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
PROJECT = 'Rayon1992'
DESCRIPTOR = PROJECT + '.uproject'
HUD_17R = '71d0e7c426ab57f4d827e6ec20b96952809f5c01763f1e91707cfc4cb1b2b0d6'
ASSETS = ('Street/Block.umap', 'Logic/BP_BlockHUD.uasset', 'Logic/BP_YardOptions.uasset',
          'Logic/BP_YardDriver17.uasset')
UNPIN = ('r.PostProcessAAQuality', 'r.VSync', 'r.ScreenPercentage', 'r.MaxAnisotropy')
PACKAGING = '/Script/UnrealEd.ProjectPackagingSettings'
ENTRY = '/Engine/Maps/Entry'
ARCHIVE = 'Rayon1992_0.17S_Win64.zip'
PREFIX = 'Rayon1992/Game/'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def read(path):
    return path.read_text(encoding='utf-8-sig')


def write(path, text):
    path.write_text(text, encoding='utf-8', newline='\n')


def _ini(text, section, settings=None, *, remove=(), add=()):
    """Preserve duplicate UE array keys, inline comments and unrelated sections."""
    settings = settings or {}
    replaced = {x.casefold() for x in (*settings, *remove)}
    lines, in_section, at, present = [], False, None, set()
    for line in text.splitlines():
        if m := re.match(r'^\s*\[([^]]+)\]', line):
            in_section = m[1].casefold() == section.casefold()
        elif in_section:
            if line.partition('=')[0].strip().casefold() in replaced:
                continue
            present.add(line.strip().casefold())
        lines.append(line)
        if in_section:
            at = len(lines)
    insert = [key + '=' + value for key, value in settings.items()]
    insert.extend(x for x in add if x.casefold() not in present)
    if insert and at is None:
        lines.extend(('', '[' + section + ']'))
        at = len(lines)
    if insert:
        lines[at:at] = insert
    return '\n'.join(lines) + '\n'


def configure(project):
    desc = project / DESCRIPTOR
    doc = json.loads(read(desc))
    require(doc.get('EngineAssociation') == '5.9', 'Expected the UE 5.9 project')
    require(not doc.get('Modules'), 'A native module already exists. Refusing to replace it.')
    doc['Modules'] = [{'Name': PROJECT, 'Type': 'Runtime', 'LoadingPhase': 'Default'}]
    plugins = doc.setdefault('Plugins', [])
    for name in ('CommonUI', 'EnhancedInput'):
        existing = [i for i in plugins if i['Name'].casefold() == name.casefold()]
        if existing:
            require(len(existing) == 1 and 'TargetAllowList' not in existing[0],
                    'Check existing plugin rules for ' + name)
            existing[0]['Enabled'] = True
        else:
            plugins.append({'Name': name, 'Enabled': True})
    write(desc, json.dumps(doc, ensure_ascii=False, indent=2) + '\n')

    config = project / 'Config'
    for ini in config.rglob('*Engine.ini'):
        source = read(ini)
        changed = _ini(source, 'SystemSettings', remove=UNPIN)
        if ini == config / 'DefaultEngine.ini':
            changed = _ini(changed, '/Script/EngineSettings.GameMapsSettings', {
                'GameInstanceClass': '/Script/Rayon1992.RayonGameInstance', 'GameDefaultMap': ENTRY})
            changed = _ini(changed, '/Script/Engine.Engine', {
                'GameViewportClientClassName': '/Script/CommonUI.CommonGameViewportClient'})
        if source != changed:
            write(ini, changed)
    game = config / 'DefaultGame.ini'
    write(game, _ini(read(game), PACKAGING,
                     {'bUseIoStore': 'False', 'UsePakFile': 'True'},
                     add=(f'+MapsToCook=(FilePath="{ENTRY}")',
                          '+MapsToCook=(FilePath="/Game/Street/Block")',
                          '+DirectoriesToAlwaysCook=(Path="/Game/UI17S")')))


def safe_item(path):
    flags = getattr(path.lstat(), 'st_file_attributes', 0)
    require(not path.is_symlink() and not flags & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            f'Use materialized files, found a link or reparse point at {path}')


def copy_source(source, project, tools):
    """No Saved, Intermediate, Git metadata, local binaries or authoring caches."""
    project.mkdir()
    shutil.copyfile(source / DESCRIPTOR, project / DESCRIPTOR)

    def ignore(folder, names):
        skip = {item for item in names if item.casefold() in
                {'.git', 'saved', 'intermediate', 'deriveddatacache', '__pycache__'}}
        for item in set(names) - skip:
            safe_item(Path(folder) / item)
        return skip

    def materialized(src, dst):
        file = Path(src)
        if file.suffix.lower() in ('.uasset', '.umap', '.ubulk', '.uexp') and file.stat().st_size < 1024:
            require(not file.read_bytes().startswith(b'version https://git-lfs.github.com/spec/'),
                    f'Local Git LFS object missing for {src}')
        return shutil.copyfile(src, dst)

    for folder in ('Config', 'Content', 'SourceArt', 'Build', 'Plugins', 'Shaders', 'Platforms'):
        item = source / folder
        if item.is_dir():
            safe_item(item)
            shutil.copytree(item, project / folder, ignore=ignore, copy_function=materialized)

    configure(project)
    modules = project / 'Source' / PROJECT
    modules.mkdir(parents=True)
    for path in (tools / 'runtime').iterdir():
        if path.name in (PROJECT + '.Target.cs', PROJECT + 'Editor.Target.cs'):
            shutil.copyfile(path, modules.parent / path.name)
        elif path.suffix in ('.h', '.cpp') or path.name == PROJECT + '.Build.cs':
            shutil.copyfile(path, modules / path.name)
    shutil.copyfile(tools / 'nav17.h', modules / 'nav17.h')


def layout(args):
    source = args.source.resolve()
    if source.is_file():
        require(source.name == DESCRIPTOR, 'Select ' + DESCRIPTOR)
        source = source.parent
    engine = args.engine.resolve()
    if engine.name.casefold() != 'engine':
        engine /= 'Engine'
    out = args.output.resolve()
    require(not os.path.lexists(args.output), 'Choose a new, nonexistent output directory')
    require(not any(out.is_relative_to(p) for p in (source, engine, HERE)),
            'Output must be outside the source, engine and tools')
    return source, engine, out


def check_inputs(source, engine, music, tools):
    for rel in (DESCRIPTOR, 'Config/DefaultEngine.ini', 'Config/DefaultGame.ini',
                'SourceArt/Block16.dsl', 'SourceArt/YardDriver17.dsl'):
        require((source / rel).is_file(), f'Missing {source / rel}')
    hud = read(source / 'SourceArt/Block16.dsl')
    require(hashlib.sha256(hud.encode()).hexdigest() == HUD_17R,
            'Local HUD differs from 17R. Preserve it and select a complete 17R copy.')
    require(not (source / 'Source').exists(), 'Unexpected native Source directory in 17R')
    for rel in ASSETS:
        asset = source / 'Content' / rel
        require(asset.is_file(), f'Missing local UE package {asset}')
        with asset.open('rb') as f:
            require(f.read(4) == bytes.fromhex('c1832a9e'), f'Unmaterialized or invalid UE package {asset}')
    for rel in ('Build/BatchFiles/Build.bat', 'Build/BatchFiles/RunUAT.bat',
                'Binaries/Win64/UnrealEditor-Cmd.exe', 'Binaries/Win64/UnrealPak.exe'):
        require((engine / rel).is_file(), f'Missing {engine / rel}')
    for rel in ('editor.py', 'nav17.h', 'runtime/Rayon1992.Build.cs', 'runtime/Rayon1992.Target.cs',
                'runtime/Rayon1992Editor.Target.cs', 'art/Yard.png', 'art/Garages.png', 'art/Ring.png'):
        require((tools / rel).is_file(), f'Missing tool or art {tools / rel}')
    require(any((tools / 'runtime').glob('*.cpp')), 'Missing native runtime')
    require(music.name.casefold() == 'menu.wav', 'Select the original Menu.wav')
    with music.open('rb') as f:
        header = f.read(12)
    require(header[:4] == b'RIFF' and header[8:] == b'WAVE', 'Expected the existing menu WAV')


def commands(engine, out, tools):
    project = out / PROJECT / DESCRIPTOR
    scripts = engine / 'Build/BatchFiles'
    return [
        ('compile', [scripts / 'Build.bat', PROJECT + 'Editor', 'Win64', 'Development',
                     '-Project=' + str(project), '-WaitMutex', '-NoHotReloadFromIDE']),
        ('import', [engine / 'Binaries/Win64/UnrealEditor-Cmd.exe', project,
                    '-run=pythonscript', '-script=' + str(tools / 'editor.py'),
                    '-unattended', '-nop4', '-NoLiveCoding', '-NullRHI', '-NoPythonPipInstall',
                    '-nosplash', '-NoSteam', '-stdout', '-FullStdOutLogOutput',
                    '-abslog=' + str(out / 'editor.log')]),
        ('cook', [scripts / 'RunUAT.bat', 'BuildCookRun', '-project=' + str(project),
                  '-target=' + PROJECT, '-platform=Win64', '-clientconfig=Development',
                  '-build', '-skipbuildeditor', '-cook', '-stage', '-package', '-pak', '-prereqs',
                  '-archive', '-archivedirectory=' + str(out / 'archive'), '-nodebuginfo',
                  '-nop4', '-unattended', '-utf8output']),
    ]


def _invoke(name, command, out, env):
    """Keep path values quoted, including spaces, Cyrillic and UE -key= arguments."""
    exe, *args = map(str, command)
    for value in (exe, *args):
        require(not any(c in value for c in '"\r\n'), 'Invalid Windows path')
    if exe.lower().endswith('.bat'):
        # cmd.exe reads an ASCII wrapper in the new output directory. Absolute
        # paths are carried by the Unicode environment, never by the OEM codepage.
        wrapper = out / (name + '.cmd')
        env = dict(env, R17_ENTRY=exe)
        invocation = ['"%R17_ENTRY%"']
        for n, arg in enumerate(args):
            key, eq, value = arg.partition('=')
            if eq and key.startswith('-'):
                env[f'R17_ARG{n}'] = value
                invocation.append(key + '="' + f'%R17_ARG{n}%' + '"')
            else:
                env[f'R17_ARG{n}'] = arg
                invocation.append(f'"%R17_ARG{n}%"' if ' ' in arg else f'%R17_ARG{n}%')
        wrapper.write_bytes(('@echo off\r\n' + ' '.join(invocation) + '\r\n').encode('ascii'))
        cmd = [str(Path(os.environ['SystemRoot']) / 'System32/cmd.exe'), '/d', '/v:off', '/c', wrapper.name]
        cwd = out
    else:
        def quote(value):
            if value.startswith('-') and '=' in value:
                key, raw = value.split('=', 1)
                return key + '="' + raw + '"'
            return subprocess.list2cmdline([value])
        cmd = ' '.join(quote(value) for value in (exe, *args))
        cwd = Path(exe).parent
    print(name, flush=True)
    log = out / (name + '.log')
    with log.open('xb') as f:
        result = subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT)
    require(result.returncode == 0, f'{name} failed ({result.returncode}), see {log}')


def checked(project, profile):
    report = json.loads(read(project / 'ui17s.checked.json'))
    require(report.get('profile') == profile and report.get('verified') is True,
            'HUD import did not verify the requested profile')
    return report


def stage_root(out):
    candidates = [p for p in (out / 'archive').iterdir()
                  if p.is_dir() and (p / 'Rayon1992.exe').is_file()]
    require(len(candidates) == 1, 'Expected one archived Win64 package')
    game, = candidates
    binary = game / PROJECT / 'Binaries/Win64'
    require(any((binary / f).is_file() for f in ('Rayon1992.exe', 'Rayon1992-Win64-Development.exe')),
            'Native game binary missing')
    require((game / 'Engine').is_dir(), 'Staged Engine directory missing')
    return game


def verify_paks(game, engine, out, env):
    paks = sorted((game / PROJECT / 'Content/Paks').glob('*.pak'))
    require(paks, 'No staged PAK')
    needed = ['engine/content/maps/entry.umap']
    needed.extend('rayon1992/content/' + name.casefold() for name in ASSETS)
    needed.extend('rayon1992/content/ui17s/' + name.casefold() + '.uasset'
                  for name in ('Yard', 'Garages', 'Ring', 'Menu', 'MX_Menu', 'SC_Music',
                               'SC_Radio', 'SC_Speech', 'SC_Fx', 'SC_Ambient'))
    if env.get('RAYON17S_INDEX') == '1':
        needed.append('rayon1992/content/logic/bp_blockindex17s.uasset')
    for i, pak in enumerate(paks):
        name = f'pak-{i}'
        _invoke(name, [engine / 'Binaries/Win64/UnrealPak.exe', pak, '-List', '-unattended'], out, env)
        listing = (out / (name + '.log')).read_bytes().decode('utf8', errors='replace')
        listing = listing.replace('\\', '/').casefold()
        needed = [path for path in needed if path not in listing]
    require(not needed, 'Missing cooked content: ' + ', '.join(needed))


def archive(game, out):
    """Leave UAT output in place. Never package user state or an old launcher."""
    result = out / ARCHIVE
    part = result.with_suffix('.partial')
    require(not result.exists(), f'Archive already exists: {result}')
    with zipfile.ZipFile(part, 'x', zipfile.ZIP_STORED, allowZip64=True) as data:
        for item in sorted(game.rglob('*')):
            safe_item(item)
            if not item.is_file():
                continue
            rel = item.relative_to(game)
            if any(s.casefold() == 'saved' for s in rel.parts) or item.suffix.lower() == '.sav':
                continue
            data.write(item, PREFIX + rel.as_posix())
        data.writestr(PREFIX + 'Rayon1992/Saved/SaveGames/', b'')
    with zipfile.ZipFile(part) as data:
        require(PREFIX + 'Rayon1992.exe' in data.namelist(), 'Missing UE bootstrap')
        bad = data.testzip()
        require(bad is None, f'ZIP CRC failure in {bad}')
    part.rename(result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('source', 'output', 'engine', 'music'):
        parser.add_argument('--' + flag, type=Path, required=True)
    parser.add_argument('--profile', choices=('player', 'qa'), default='player')
    parser.add_argument('--index', action='store_true', help='Experimental actor index in staging only')
    parser.add_argument('--plan', action='store_true', help='Print planned commands without copying or running UE')
    args = parser.parse_args()
    source, engine, out = layout(args)
    project = out / PROJECT
    music = args.music.resolve()
    steps = commands(engine, out, HERE)
    if args.plan:
        print(json.dumps({'source': source, 'project': project, 'profile': args.profile,
                          'index': args.index, 'commands': steps, 'zip': out / ARCHIVE},
                         default=str, ensure_ascii=False, indent=2))
        return
    require(sys.platform == 'win32', 'UE 5.9 Win64 toolchain required. --plan is offline.')
    check_inputs(source, engine, music, HERE)
    out.mkdir(parents=True, exist_ok=False)
    copy_source(source, project, HERE)
    env = dict(os.environ, RAYON17S_PROJECT=str(project), RAYON17S_PROFILE=args.profile,
               RAYON17S_MUSIC=str(music), RAYON17S_INDEX=str(int(args.index)),
               PYTHONDONTWRITEBYTECODE='1')
    for name, cmd in steps:
        _invoke(name, cmd, out, env)
        if name == 'import':
            checked(project, args.profile)
    game = stage_root(out)
    verify_paks(game, engine, out, env)
    result = archive(game, out)
    record = {'archive': result.name, 'bytes': result.stat().st_size, 'sha256': sha(result),
              'profile': args.profile, 'index': args.index, 'target': 'Win64 Development',
              'entry': PREFIX + 'Rayon1992.exe', 'playtested': False}
    write(out / 'package.json', json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        raise SystemExit(str(exc))
