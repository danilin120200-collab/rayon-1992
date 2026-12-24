"""Collect the current build's own diagnostic evidence locally. No upload."""
import json
from pathlib import Path
import re
import statistics
import zipfile

CASES = ('timing', 'load', 'insights', 'panels', 'atlas', 'prefs', 'flow', 'movie', 'fps')
SIGNAL = re.compile(r'(?i)fatal error|(?:error|warning):|failed to load|assertion failed|traceback|'
                    r'RuntimeError:|ValueError:|entry_fallbacks|logexit:|logwindows: error|'
                    r'LogAutomationTool: Error|known issues with graphics driver|message (?:box|dialog)')


def produce(out):
    def scrub(text):
        for p in (out, Path.home()):
            for name in {str(p), p.as_posix()}:
                if len(name) > 3:
                    text = re.sub(re.escape(name), '<BUILD>' if p == out else '<HOME>', text, flags=re.I)
        return re.sub(r'(?i)(-?(?:password|token|apikey|access_token|auth_password)=)(?:"[^"]*"|\S+)', r'\1***', text)

    def json_data(name):
        p = out / name
        return json.loads(p.read_text('utf-8-sig')) if p.is_file() else {}

    def add(name, value):
        z.writestr(name, scrub(json.dumps(value, ensure_ascii=False, indent=2)) + '\n')

    plan = json_data('plan.json')
    if not plan:
        return
    summary = {'profile': plan['profile'], 'marker': 'World15.Visible',
               'cache': 'unknown', 'time_unit': 'seconds', 'cases': {}}
    with zipfile.ZipFile(out / 'Report_17S.zip', 'x', zipfile.ZIP_DEFLATED) as z:
        for name in ('plan', 'checks', 'imported', 'pak'):
            value = json_data(name + '.json')
            if value:
                add(name + '.json', value)
        for log in ('import.log', 'editor.log', 'compiler.txt', 'cook.log'):
            if not (out / log).is_file():
                continue
            with (out / log).open(encoding='utf-8-sig', errors='replace') as f:
                items = [f'{n}  {scrub(s.strip()[:1600])}' for n,s in enumerate(f, 1) if SIGNAL.search(s)]
            z.writestr('lines/' + log + '.txt', '\n'.join(items[:150] + (items[-100:] if len(items) > 250 else items[150:])))
        for key in CASES:
            data = json_data(key + '/results.json')
            if not data:
                continue
            keep = {}
            times = []
            for name, run in data['runs'].items():
                row = {k:v for k,v in run.items() if k not in ('args', 'log_tail', 'csv', 'trace', 'movie')}
                row['screenshot_count'] = len(row.pop('screens', []))
                keep[name] = row
                if key in ('timing','load') and run.get('ok') and not run.get('dialogs') and run.get('visible_s') is not None:
                    times.append(run['visible_s'])
            if key in ('timing','load') and len(times) == len(keep) and len(times) >= 2:
                summary['cases'][key] = dict(first_s=times[0], repeat_s=times[1:],
                    repeat_median_s=round(statistics.median(times[1:]), 4))
            add(key + '.json', keep)
        add('summary.json', summary)
    print('Local report:', out / 'Report_17S.zip', flush=True)
