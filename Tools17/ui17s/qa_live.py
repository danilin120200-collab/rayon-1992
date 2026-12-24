"""Probe a Windows 17S Development archive directly, without a launcher.

python qa_live.py archive/Windows D:/qa/run1 --case all
python qa_live.py archive D:/qa/run2 --case bench --repeat 3 --save D:/backup/RayonSlot2.sav
No RHI override or unattended mode. Timings include log flushing and measure
the first observed World15.Visible (fifth HUD frame), not main-menu readiness.
"""
import argparse
import math
from pathlib import Path
import re
import shutil
import sys
import time

if __package__:
    from . import qa
else:
    import qa

FLAGS = {'bench': ['Bench'], 'panels': ['Panels17S'], 'prefs': ['PrefsCheck17S'], 'flow': ['Flow17S'],
         'atlas': ['Atlas17S'], 'movie': ['Atlas17S', 'AtlasMovie17S']}
DONE = {'bench': 'Test.Complete', 'panels': '17S.Panels.Done', 'flow': 'Nav.ExplicitQuit',
        'prefs': '17S.PrefsCheck.Done', 'atlas': '17S.Atlas.Done', 'movie': '17S.Atlas.Done'}
FRAMES = {
    'panels': [45, 79, 98, 139, 153, 159, 165, 171, 177, 183, 189, 205, 238, 285, 315, 351, 398],
    'atlas': [53, 82, 125, 155, 181, 217, 238, 285, 314, 347, 395],
    'movie': list(range(45, 405, 3)),
    'prefs': [60, 75, 93, 130, 170, 235, 590, 640],
    'flow': [38, 51, 58, 74, 85, 123, 32, 64],  # last two are after OpenLevel
    'bench': [],
}


def package(root):
    # Ignore any outer bootstrap executable. UE's content-only executable
    # requires the project name relative to Engine/Binaries/Win64.
    roots = [p for p in (root, root / 'Windows', root / 'archive/Windows')
             if (p / 'Rayon1992/Content/Paks').is_dir()]
    if len(roots) != 1:
        raise ValueError('Expected exactly one UAT Windows archive')
    base = roots[0].resolve()
    exe, pak, native = qa.packaged_files(base)
    if not exe.resolve().is_relative_to(base) or not pak.resolve().is_relative_to(base):
        raise ValueError('Executable or pak outside archive')
    if (base / 'Rayon1992/Saved/SaveGames').exists():
        raise ValueError('Use a clean development archive without player saves')
    return exe, native


def arguments(case, folder, native, slot=None, trace=False):
    first = '/Game/Street/Block' if native else '../../../Rayon1992/Rayon1992.uproject'
    args = [first, '-NoSteam', '-windowed', '-ResX=1280', '-ResY=720',
            '-UserDir=' + str(folder / 'profile'), '-abslog=' + str(folder / 'runtime.log'),
            '-ForceLogFlush', *['-Rayon' + flag for flag in FLAGS[case]]]
    if slot is None:
        args.append('-RayonNew')
    else:
        args.extend(['-RayonContinue', f'-RayonSlot{slot}'])
    if trace:
        args += ['-NoTraceServer', '-trace=default,loadtime,assetloadtime,file,task',
                 '-statnamedevents', '-tracefile=' + str(folder / 'assets.utrace')]
    return args


def diagnostics(text, case, screens, slot=None):
    data = qa.log_data(text)
    # Only complete Blueprint log lines are evidence. Command echoes are not.
    events = [m[1] for line in text.splitlines() if (m := qa.BP.search(line))
              and m[1].startswith(('17S.', 'World15.', 'Block.', 'Test.', 'Slot14.', 'Nav.', 'Way.'))]
    data['events'] = events
    required = ['Block.Ready', '17S.Prefs.Applied', qa.READY, DONE[case]]
    if case in ('atlas', 'movie'):
        required += ['17S.Atlas.Route.PASS', '17S.Atlas.Center', '17S.Atlas.Zoom', '17S.Atlas.Drag']
    if slot is not None:
        required.append(f'Slot14.Restored.{slot}')
    if case == 'flow':
        required += ['Nav.Open', 'Nav.TimeFrozen', 'Nav.Resume']
    errors = ['Missing ' + name for name in required if name not in events]
    if case == 'flow':
        saved = [m[-1] for m in events if re.fullmatch(r'Slot14\.Saved\.RayonSlot[1-5]', m)]
        if len(saved) != 1:
            errors.append('Expected one new manual slot')
        else:
            sequence = [qa.READY, 'Nav.Open', 'Slot14.Saved.RayonSlot' + saved[0],
                        'Nav.TimeFrozen', 'Nav.Resume', 'Slot14.Restored.' + saved[0],
                        qa.READY, 'Nav.Open', 'Nav.ExplicitQuit']
            if [x for x in events if x in sequence] != sequence:
                errors.append('Expected save, resume, same-slot restore and exit from pause')
    if not text.strip():
        errors.append('Missing or empty runtime log')
    if qa.READY in events:
        if DONE[case] in events and events.index(DONE[case]) < events.index(qa.READY):
            errors.append('Case completed before the world was visible')
        if slot is not None and f'Slot14.Restored.{slot}' not in events[:events.index(qa.READY)]:
            errors.append('Requested slot was not restored before first visible frame')
    errors.extend(x for x in events if x.endswith(('.FAIL', 'WriteFailed', '.PauseDrift', '.Timeout')))
    if data['error_lines'] or not data['clean_exit']:
        errors.append('Engine errors or missing clean exit')
    if case in ('atlas', 'movie', 'panels'):
        prefix = '17S.Panels.Shot.' if case == 'panels' else '17S.Atlas.Shot.'
        if [x for x in events if x.startswith(prefix)] != [prefix + str(n) for n in FRAMES[case]]:
            errors.append('Missing or unexpected Shot markers')
    if len(screens) != len(FRAMES[case]):
        errors.append(f'Expected {len(FRAMES[case])} screenshots, found {len(screens)}')
    return dict(data, screens=screens, errors=errors)


def screenshots(folder):
    result = []
    for path in sorted((folder / 'profile').rglob('*.png')):
        if 'screenshots' not in [s.lower() for s in path.relative_to(folder).parts]:
            continue
        if not path.resolve().is_relative_to(folder) or path.stat().st_size <= 100:
            continue
        with path.open('rb') as f:
            if f.read(8) != b'\x89PNG\r\n\x1a\n':
                continue
            f.seek(-12, 2)
            if f.read() != b'\0\0\0\0IEND\xaeB`\x82':
                continue
        result.append(str(path.relative_to(folder.parent)))
    return result


def probe(exe, native, case, folder, timeout, save=None, trace=False):
    profile = folder / 'profile'
    profile.mkdir(parents=True, exist_ok=False)
    slot = None
    if save:
        slot = int(save.stem[-1])
        target = profile / 'Saved/SaveGames' / f'RayonSlot{slot}.sav'
        target.parent.mkdir(parents=True)
        shutil.copyfile(save, target)
        if qa.sha256(target) != qa.sha256(save):
            raise ValueError('Save copy verification failed')
    log = folder / 'runtime.log'
    args = arguments(case, folder, native, slot, trace)
    status = dict(case=case, args=args, dialogs=[], visible_s=None, exit_code=None, timed_out=False)
    start = time.perf_counter()
    issues = []
    try:
        status['visible_s'], status['exit_code'] = qa.run_game(exe, args, log, timeout, status['dialogs'])
    except (TimeoutError, OSError) as exc:
        status['timed_out'] = isinstance(exc, TimeoutError)
        issues.append(str(exc))
    status['elapsed_s'] = round(time.perf_counter() - start, 4)
    if status['timed_out'] and not status['dialogs']:
        issues.append('Timeout. Check the last log lines for a blocked startup or unobserved dialog')
    if status['dialogs']:
        issues.append('Native dialog detected. Timing invalid')
    if status['visible_s'] is None or status['exit_code'] != 0:
        issues.append('No live ready timestamp or abnormal process exit')
    text = qa.read_text(log) if log.is_file() else ''
    status.update(diagnostics(text, case, screenshots(folder), slot))
    if not any(profile.rglob('UI17Ready.sav')):
        issues.append('Missing UI17Ready.sav under the isolated profile')
    if case == 'flow':
        if not any(profile.rglob('UI17Home.sav')) or any(profile.rglob('UI17Pause.sav')):
            issues.append('Missing home signal or stale pause flag')
    if trace:
        path = folder / 'assets.utrace'
        if path.is_file() and path.stat().st_size:
            status['trace'] = str(path)
        else:
            issues.append('Missing trace')
    status['errors'] += issues
    if case == 'movie' and not status['errors']:
        from movie_live import make_movie
        path = folder / 'Atlas17S.mov'
        # AtlasDemo uses 1/30 s steps and one Shot every three ticks. This
        # clip follows the demo clock, not the throughput of the GPU.
        frames = [(i / 10, folder.parent / p) for i, p in enumerate(status['screens'])]
        try:
            make_movie(frames, path)
            status.update(movie=str(path), movie_fps=10, movie_clock='AtlasDemo17S')
        except (ValueError, OSError) as exc:
            status['errors'].append(str(exc))
    if status['errors']:
        status['log_tail'] = text.splitlines()[-25:]
    status['ok'] = not status['errors']
    status['review_warnings'] = bool(status['warnings'])
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--case', choices=['all', *FLAGS], default='all')
    parser.add_argument('--timeout', type=float, default=120)
    parser.add_argument('--repeat', type=int, default=1)
    parser.add_argument('--save', type=Path)
    parser.add_argument('--trace', action='store_true')
    a = parser.parse_args()
    if sys.platform != 'win32':
        parser.error('Run on Windows with a packaged Development build')
    if not math.isfinite(a.timeout) or a.timeout <= 0 or a.repeat < 1:
        parser.error('Specify a positive finite timeout and repeat count')
    if a.save and (a.case != 'bench' or not a.save.is_file()
                   or not re.fullmatch(r'RayonSlot[0-5]\.sav', a.save.name, re.I)):
        parser.error('--save accepts a RayonSlot0..5.sav with --case bench')
    root, out = a.archive.resolve(), a.output.resolve()
    exe, native = package(root)
    if out.is_relative_to(root) or 'savegames' in [part.lower() for part in out.parts]:
        parser.error('Choose a new directory outside the archive and save folders')
    out.mkdir(parents=True, exist_ok=False)
    report = dict(exe=str(exe), cache='unknown', marker=qa.READY, runs={})
    cases = ['bench', 'panels', 'atlas', 'prefs', 'flow'] if a.case == 'all' else [a.case]
    review = False
    for case in cases:
        for i in range(1, a.repeat + 1):
            name = f'{case}-{i}'
            data = probe(exe, native, case, out / name, a.timeout, a.save, a.trace)
            report['runs'][name] = data
            qa.dump(out / 'results.json', report)
            print(name, 'ok' if data['ok'] else 'failed', data['visible_s'], 's',
                  len(data['warnings']), 'warnings', flush=True)
            if not data['ok']:
                print(data['errors'], flush=True)
                return 1
            review |= data['review_warnings']
    return 2 if review else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError) as err:
        sys.exit(str(err))
