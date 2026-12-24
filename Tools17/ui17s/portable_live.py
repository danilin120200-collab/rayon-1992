"""Offline Windows copy. Inputs are never modified, executed or uploaded.

python portable_live.py D:/17S/Rayon1992 D:/UI17S_player D:/local/Rayon1992
Requires a compatible, already working 17S launcher and a completed player test.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile

LAUNCHER = Path('Rayon1992.exe')
ENGINE = Path('Engine/Binaries/Win64/UnrealGame.exe')
PAK = Path('Rayon1992/Content/Paks/Rayon1992-Windows.pak')
MUSIC = Path('Game/Music/Menu.wav')
CONFIG = Path('Engine/Config/StagedBuild_Rayon1992.ini')
CASES = {'timing', 'insights', 'panels', 'atlas', 'prefs', 'movie', 'flow'}
SKIP = {'saved', 'savegames', 'saves', 'cache', 'caches', 'logs', 'crashes',
        'deriveddatacache', 'intermediate', 'backup', 'backups', 'screenshots',
        'webcache', 'qa', '.git', '__pycache__'}
JUNK = {'.sav', '.tmp', '.bak', '.log', '.dmp', '.cache', '.upipelinecache',
        '.rec', '.utrace', '.pdb', '.old', '.zip', '.7z'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def local(path):
    info = path.lstat()
    require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT, f'Linked file or junction: {path}')
    return path


def file(root, rel):
    path = root
    for part in Path(rel).parts:
        path = local(path / part)
    require(path.is_file() and path.stat().st_size, f'Missing or empty: {path}')
    return path


def inventory(root):
    def fail(err):
        raise err
    for folder, dirs, names in os.walk(root, onerror=fail):
        dirs[:] = [d for d in dirs if d.casefold() not in SKIP]
        for d in dirs:
            local(Path(folder) / d)
        for name in names:
            path = local(Path(folder) / name)
            require(path.is_file(), f'Unexpected file {path}')
            if path.suffix.casefold() not in JUNK:
                yield path.relative_to(root)


def containers(paths, expected):
    bundle = {p for p in paths if p.suffix.casefold() in
              {'.pak', '.utoc', '.ucas', '.sig', '.patch', '.pakchunk'}}
    require(bundle == {expected}, 'Expected a single matching unsigned Rayon1992 PAK without IoStore or patches')


def receipts(build):
    def read(name):
        data = json.loads(file(build, name).read_text('utf-8-sig'))
        require(isinstance(data, dict), f'Invalid receipt: {name}')
        return data
    plan, imp, checks, pak = (read(name + '.json') for name in ('plan', 'imported', 'checks', 'pak'))
    candidate = file(build, 'Rayon1992/SourceArt/Block16.dsl')
    source = digest(candidate)
    require(plan.get('profile') == imp.get('profile') == 'player' and imp.get('verified') is True
            and source == plan['candidate']['sha256'] == imp.get('source') == pak.get('source'),
            'Expected the verified player import and matching HUD')
    require(CASES <= checks.keys() and all(type(n) is int and n == 0 for n in checks.values()),
            'Missing player checks, warnings pending review, or failed tests')
    return pak['pak_sha256']


def mirror(base, build, out):
    base, build = local(base).resolve(), local(build).resolve()
    out = out.resolve()
    require(not out.exists() and not out.is_relative_to(base) and not out.is_relative_to(build)
            and not base.is_relative_to(build) and not build.is_relative_to(base),
            'Use separate input folders and a new destination outside both')
    for path in (base, build, out):
        require(not path.drive.startswith('\\\\'), 'Use local paths only')
    expected = receipts(build)
    stage = local(local(build / 'archive') / 'Windows')
    files = set(inventory(base))
    paths = set(inventory(stage))
    candidates = [rel for rel in (PAK, PAK.with_name('Rayon1992-WindowsNoEditor.pak'))
                  if rel in paths]
    require(len(candidates) == 1, 'Expected one Windows PAK for Rayon1992')
    pak = candidates[0]
    containers(files, 'Game' / pak)
    containers(paths, pak)
    file(base, 'Game' / pak)
    file(base, MUSIC)
    loader = file(base, LAUNCHER).read_bytes()
    require(loader.startswith(b'MZ') and all(any(flag.encode(enc) in loader
            for enc in ('ascii', 'utf-16-le')) for flag in ('UI17Pause', 'UI17Ready', 'UI17Background')),
            'Launcher lacks the 17S pause, readiness or focus protocol')
    require({p for p in files if p.suffix.casefold() == '.exe'} == {LAUNCHER, 'Game' / ENGINE},
            'Unexpected executable in portable package')
    for rel in (ENGINE, CONFIG):
        require(digest(file(base, 'Game' / rel)) == digest(file(stage, rel)),
                f'Different engine or project configuration: {rel}')
    replacement = file(stage, pak)
    require(digest(replacement) == expected, 'Player PAK differs from the tested build')
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix='portable17s-') as tmp:
        copy = Path(tmp) / 'candidate'
        for rel in sorted(files):
            src = replacement if rel == 'Game' / pak else base / rel
            dst = copy / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            require(digest(dst) == (expected if src == replacement else digest(src)),
                    f'Copy verification failed: {rel}')
        require(not out.exists(), 'Destination already exists')
        copy.rename(out)
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('portable17s', 'tested_player_build', 'new_output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    require(sys.platform == 'win32', 'Run on Windows')
    value = mirror(args.portable17s, args.tested_player_build, args.new_output)
    print(f'Created {args.new_output} with player PAK SHA-256 {value}. Launcher not tested.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as err:
        sys.exit(str(err))
