"""QA-only 17S HUD frame cap checks in a disposable Windows Development profile.

    python fps_live.py archive/Windows D:/qa/fps-01

Ten independent runs of the normal RayonBench route, no slot seeding, fixed
time step or forced CVar writes. Exit 1 for invalid measurements or overshoot,
2 for warnings/inconclusive performance, 0 for a clean matrix with headroom.
"""
import argparse
import math
from pathlib import Path
import re
import sys

if __package__:
    from . import qa, qa_live
else:
    import qa, qa_live

CASES = tuple((name, limit) for name, _, limit in qa.plan('limits', 1))
PHASES = ('Start', 'Drive', 'Stop')


def flag(cap, sync):
    if (cap, sync) not in [pair for _, pair in CASES]:
        raise ValueError('Unknown frame rate case')
    return f'RayonFPS17S{cap}V{sync}'


def instrument(source: str) -> str:
    """Call only for the QA cook, after the normal HUD transformations."""
    def param(key):
        return f'(`KismetSystemLibrary.ParseParam` (`KismetSystemLibrary.GetCommandLine`) "{key}")'

    def once(body, old, new):
        if body.count(old) != 1:
            raise ValueError('Missing or ambiguous FPS probe anchor: ' + old)
        return body.replace(old, new)

    if 'RayonFPS17S' in source or '17S.FPS.Request.' in source:
        raise ValueError('FPS probes already present')
    tick = '(event `self.ReceiveTick`'
    if source.count(tick) != 1:
        raise ValueError('Expected a single 17S HUD tick')
    boot, rest = source.split(tick)
    apply = '(set `self.Apply17S` true)'
    if not (boot.index('"17S.Prefs.Restored"') < boot.index(apply) < boot.index('"RayonBench"')):
        raise ValueError('Changed 17S initialization order')
    # A launcher -ExecCmds assignment would be overwritten by the first HUD draw.
    # Instead override only the two runtime preferences before their normal use.
    rows = []
    for _, (cap, sync) in CASES:
        rows.append(f'''(if {param(flag(cap, sync))}
            (set `self.P17FPS` {cap}) (set `self.P17VSync` {sync})
            (`KismetSystemLibrary.PrintString` "17S.FPS.Request.{cap}.{sync}" false true))''')
    request = '(if ' + param('RayonBench') + '\n        ' + '\n        '.join(rows) + ')'
    boot = once(boot, apply, request + '\n    ' + apply)
    enabled = '(or ' + ' '.join(param(flag(*pair)) for _, pair in CASES) + ')'

    def sample(phase):
        # Read back actual engine state, never infer it from the request marker.
        return f'''(if {enabled}
            (`KismetSystemLibrary.PrintString` (`KismetStringLibrary.Concat_StrStr` "17S.FPS.{phase}.Max."
                (`KismetStringLibrary.Conv_DoubleToString` (`KismetSystemLibrary.GetConsoleVariableFloatValue` "t.MaxFPS"))) false true)
            (`KismetSystemLibrary.PrintString` (`KismetStringLibrary.Concat_StrStr` "17S.FPS.{phase}.Sync."
                (`KismetStringLibrary.Conv_IntToString` (`KismetSystemLibrary.GetConsoleVariableIntValue` "r.VSync"))) false true))'''

    for action, phase in [('start', 'Start'), ('stop', 'Stop')]:
        command = f'(`KismetSystemLibrary.ExecuteConsoleCommand` "csvprofile {action}")'
        before = '(if (== (`self.AutoMode`) 2) '
        commands = [sample(phase), command] if action == 'start' else [command, sample(phase)]
        boot = once(boot, before + command + ')', before + '\n    '.join(commands) + ')')
    gas = '(`KismetSystemLibrary.PrintString` "Test.Gas" false true)'
    boot = once(boot, gas, gas + '\n    (if (== (`self.AutoMode`) 2) ' + sample('Drive') + ')')
    return boot + tick + rest


def arguments(folder, native, cap, sync):
    args = qa_live.arguments('bench', folder, native)
    # No per-line forced flushing during the measured run. This isn't a boot timer.
    return [x for x in args if x != '-ForceLogFlush'] + ['-' + flag(cap, sync)]


def assess(status, cap, sync, csv_text):
    events = status['events']
    request = f'17S.FPS.Request.{cap}.{sync}'
    probes = [event for event in events if event.startswith('17S.FPS.')]
    if len(probes) != 7 or probes[0] != request:
        raise ValueError('Missing or ambiguous probe. Use a QA build with fps_live.instrument')
    order = [request, '17S.Prefs.Applied', qa.READY, *probes[1:3], 'Test.Gas',
             *probes[3:5], 'Test.End', *probes[5:], 'Test.Complete']
    if [event for event in events if event in order] != order:
        raise ValueError('Invalid benchmark event order or duplicate settings application')
    samples = {}
    for i, phase in enumerate(PHASES):
        values = {}
        for j, (suffix, var) in enumerate((('Max', 't.maxfps'), ('Sync', 'r.vsync'))):
            prefix = f'17S.FPS.{phase}.{suffix}.'
            event = probes[1 + 2*i + j]
            if not event.startswith(prefix) or not re.fullmatch(r'\d+(?:\.\d+)?', event[len(prefix):]):
                raise ValueError('Malformed CVar readback: ' + event)
            values[var] = float(event[len(prefix):])
        samples[phase] = values
    status['readbacks'] = samples
    status['frames'] = qa.frame_data(csv_text)
    if any(v != {'t.maxfps': cap, 'r.vsync': sync} for v in samples.values()):
        raise ValueError('Requested and observed CVars differ during capture')
    status['cap_result'] = qa.limit_result(dict(status, cvars=samples['Stop']), cap, sync)
    if status['cap_result'] not in ('baseline', 'near_target', 'below_target_inconclusive'):
        raise ValueError(status['cap_result'])


def probe(exe, native, folder, cap, sync, timeout):
    qa.avoid_overlap()
    profile = folder / 'profile'
    profile.mkdir(parents=True, exist_ok=False)
    args = arguments(folder, native, cap, sync)
    log = folder / 'runtime.log'
    dialogs = []
    code = None
    issues = []
    try:
        _, code = qa.run_game(exe, args, log, timeout, dialogs)
    except (TimeoutError, OSError) as exc:
        issues.append(str(exc))
    text = qa.read_text(log) if log.is_file() else ''
    result = qa_live.diagnostics(text, 'bench', qa_live.screenshots(folder))
    result.update(args=args, target=cap, vsync=sync, dialogs=dialogs, exit_code=code)
    if dialogs or code != 0:
        issues.append('Dialog or abnormal exit during capture')
    result['isolated'] = (any(profile.rglob('UI17Ready.sav'))
                          and not any(profile.rglob('RayonSettings17.sav'))
                          and '17S.Prefs.Restored' not in result['events'])
    if not result['isolated']:
        issues.append('Missing isolated profile marker or unexpected settings write')
    csvs = list((profile / 'Saved/Profiling/CSV').glob('*.csv'))
    if len(csvs) != 1 or not csvs[0].resolve().is_relative_to(profile):
        issues.append('Expected exactly one fresh UE profiling CSV in this run')
    else:
        result['csv'] = str(csvs[0])
        try:
            assess(result, cap, sync, qa.read_text(csvs[0]))
        except (ValueError, OSError) as exc:
            issues.append(str(exc))
    result['errors'] += issues
    return result


def verdict(run, baseline):
    if run['errors']:
        return 'invalid'
    if run['target'] == 0:
        return 'baseline'
    if not baseline or baseline['errors']:
        return 'missing_baseline'
    if run['cap_result'] != 'near_target':
        return run['cap_result']
    # At refresh rate with VSync, matching a cap is not proof of enforcement.
    if baseline['frames']['fps'] <= run['target'] * 1.03:
        return 'insufficient_headroom'
    return 'near_target'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--timeout', type=float, default=180)
    args = parser.parse_args()
    if sys.platform != 'win32':
        parser.error('Run on Windows with a standalone Development QA archive')
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error('Timeout must be finite and positive')
    root, out = args.archive.resolve(), args.output.resolve()
    exe, native = qa_live.package(root)
    if out.is_relative_to(root) or 'savegames' in [part.lower() for part in out.parts]:
        parser.error('Choose a new directory outside the archive and save folders')
    out.mkdir(parents=True, exist_ok=False)
    report = dict(exe=str(exe), expected=len(CASES), runs={})
    baselines = {}
    code = 0
    for name, (cap, sync) in CASES:
        run = probe(exe, native, out / name, cap, sync, args.timeout)
        if cap == 0:
            baselines[sync] = run
        run['verdict'] = verdict(run, baselines.get(sync))
        report['runs'][name] = run
        qa.dump(out / 'results.json', report)
        print(name, run['verdict'], run.get('frames', {}).get('fps'), 'FPS', *run['errors'], flush=True)
        if run['errors']:
            code = 1
            if not run['isolated'] or run['dialogs'] or run['exit_code'] != 0 or 'readbacks' not in run:
                break
        elif not code and (run['warnings'] or run['verdict'] not in ('baseline', 'near_target')):
            code = 2
    return code


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError) as err:
        sys.exit(str(err))
