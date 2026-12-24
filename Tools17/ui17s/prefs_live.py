"""Targeted corrections to the authoring HUD's 17S settings graph."""
import re


def _replace(s, old, new, n=1):
    if s.count(old) != n:
        raise ValueError(f'Unexpected 17S settings graph near {old[:75]!r}')
    return s.replace(old, new)


def _line(s, needle):
    rows = [line for line in s.splitlines() if needle in line]
    if len(rows) != 1:
        raise ValueError('Missing or ambiguous 17S setting: ' + needle)
    return rows[0]


def _number(s):
    # -1 is an empty field. Zero is a valid, explicit request to remove the cap.
    s = _replace(s, '(set `self.Number17S` 0) (set `self.Type17S` 1)',
                 '(set `self.Number17S` -1) (set `self.Type17S` 1)', 4)
    display = '(`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Conv_IntToString` (`self.Number17S`)) "_")'
    s = _replace(s, display, f'(`KismetMathLibrary.SelectString` "_" {display} (< (`self.Number17S`) 0))', 4)
    # Detect each key edge independently. Keep the held-key fallback for paused input.
    def edge(m):
        held = m[0]
        pressed = held.replace('IsInputKeyDown', 'WasInputKeyJustPressed')
        return f'(or {pressed} (and {held} (not (`self.HeldAux17S`))))'

    digits = _line(s, 'pc (struct :`KeyName` "NumPad0"))) (set `self.Digit17S` 0)')
    key = r'\(`PlayerController.IsInputKeyDown` pc \(struct :`KeyName` "[A-Za-z0-9]+"\)\)'
    edges, n = re.subn(key, edge, digits)
    if n != 20:
        raise ValueError('Expected two complete 17S digit rows')
    start = s.index(digits)
    end = s.index('         (else', s.index('(set `self.HeldAux17S`', start))
    commit = _line(s, '(if (or pressClick pressEnter) (if (== (`self.Row17S`) 0) (set `self.E17FPS`')
    commit = _replace(commit, 'pressEnter) (if', 'pressEnter) (if (>= (`self.Number17S`) 0) (if')
    commit = _replace(commit, ' (set `self.Type17S` 0)', ') (set `self.Type17S` 0)')
    # HeldAux must track physical state, not the one-frame key edge.
    down = ' '.join(re.findall(key, digits))
    back = '(`PlayerController.IsInputKeyDown` pc (struct :`KeyName` "BackSpace"))'
    keys = f"""{edges}
                (if (and (>= (`self.Digit17S`) 0) (< (`self.Number17S`) 100))
                   (set `self.Number17S` (`KismetMathLibrary.Clamp` (+ (* 10 (`KismetMathLibrary.Clamp` (`self.Number17S`) 0 99)) (`self.Digit17S`)) 0 300)))
                (if {edge(re.fullmatch(key, back))}
                   (set `self.Number17S` (`KismetMathLibrary.SelectInt` -1 (`KismetMathLibrary.FFloor` (/ (`KismetMathLibrary.Conv_IntToDouble` (`self.Number17S`)) 10.0)) (< (`self.Number17S`) 10))))
{commit}
           (set `self.HeldAux17S` (or {down} {back}))
"""
    return s[:start] + keys + s[end:]


def _display(s):
    # WindowedFullscreen always uses desktop size. Keep the saved size available
    # for the next switch to windowed/exclusive mode, without showing a fake size.
    row = _line(s, '(set `self.E17Resolution` (+')
    s = _replace(s, row, _replace(row, '(if (== (`self.Row17S`) 1)',
        '(if (and (== (`self.Row17S`) 1) (!= (`self.E17Mode`) 1))'))
    label = _line(s, '(`self.DrawText` (select `int` (`self.E17Resolution`)')
    value = label[len('(`self.DrawText` '):label.index(' (struct :`R`')]
    s = _replace(s, value, f'(`KismetMathLibrary.SelectString` "Рабочий стол" {value} (== (`self.E17Mode`) 1))')
    old = '(or (!= (`self.P17Mode`) (`self.E17Mode`)) (!= (`self.P17Resolution`) (`self.E17Resolution`)))'
    s = _replace(s, old, '''(or (!= (`self.P17Mode`) (`self.E17Mode`))
                 (and (!= (`self.E17Mode`) 1) (or (!= (`self.P17Width`) (`self.E17Width`)) (!= (`self.P17Height`) (`self.E17Height`)))))''')
    # A click arriving on the expiry frame must never win over rollback.
    expired = '(and (== (`self.MenuPage`) 5) (>= (`GameplayStatics.GetRealTimeSeconds`) (`self.Timeout17S`)))'
    s = _replace(s, f'(if {expired} (set `self.MenuPulse` true))',
                 f'(if {expired} (set `self.Confirm17S` false) (set `self.MenuPulse` true))')
    # DrawHUD may be suspended while minimized. The HUD ticks while paused.
    # Reuse the exact mode/size application block, including desktop fallback.
    restore = _line(s, '(set `self.P17Resolution` (`self.E17Resolution`)) (set `self.P17Mode`').strip()
    first = _line(s, '(if (or (not (`self.PrefsLive17S`)) (!= (`self.Mode17S`)')
    last = _line(s, '(`GameUserSettings.ApplyResolutionSettings` user17S')
    block = s[s.index(first):s.index(last) + len(last)].replace('user17S', 'restoreUser17S')
    tick = '(event `self.ReceiveTick` (params (DeltaSeconds))'
    return _replace(s, tick, tick + f"""
    (if {expired}
        (set `self.Confirm17S` false)
        {restore}
        (bind restoreUser17S (`GameUserSettings.GetGameUserSettings`))
{block}
        (set `self.MenuPage` 1)
        (`KismetSystemLibrary.PrintString` "17S.Screen.Reverted" false true))""")


def _save(s):
    # Apply17S runs at the start of the next DrawHUD. Persist the engine values
    # only after application, and only if the existing versioned slot succeeded.
    # Store gameplay's FPS, never the transient pause/background limit.
    bind = '(bind user17S (`GameUserSettings.GetGameUserSettings`))'
    s = _replace(s, bind, bind + '''
       (`GameUserSettings.SetFrameRateLimit` user17S (`KismetMathLibrary.Conv_IntToDouble` (`self.P17FPS`)))''')
    start = _line(s, '(if (`self.Save17S`)')
    end = _line(s, '"17S.Prefs.WriteFailed"')
    block = s[s.index(start):s.index(end) + len(end)]
    s = _replace(s, block, '')
    confirm = '(`GameUserSettings.ConfirmVideoMode` userForSave17S)'
    block = _replace(block, confirm, confirm + '''
          (`GameUserSettings.SaveSettings` userForSave17S)''')
    applied = _line(s, '"17S.Prefs.Applied"')
    return _replace(s, applied, applied + '\n' + block)


def patch(source: str) -> str:
    """Return a 17S candidate, refusing unknown or partially applied revisions."""
    if source.count('"t.MaxFPS "') != 2 or source.count('"RayonSettings17"') != 3:
        raise ValueError('Expected the 17S gameplay HUD with versioned settings')
    return _save(_display(_number(source)))
