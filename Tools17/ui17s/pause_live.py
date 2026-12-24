"""Pause, submenu input and radio transitions for the original 17S HUD."""
import re

TICK = '(event `self.ReceiveTick`'
DRAW = '(event `self.ReceiveDrawHUD`'
BACK = '(and mouseOK (>= pointerU 826.0) (< pointerU 1001.0) (>= pointerV 4.0) (< pointerV 67.0))'
FM = '(`self.Radio135`)'
TIME = '(`GameplayStatics.GetRealTimeSeconds`)'
PENDING = '(`self.Unmute17S`)'
OWNED = '(`self.MutedFM17S`)'


def one(text, old, new):
    if text.count(old) != 1:
        raise ValueError('17S pause anchor is ambiguous or missing: ' + old[:80])
    return text.replace(old, new)


def controls(draw):
    # A stationary system pointer must not select a different item when a
    # scripted route shows the OS cursor for the first time.
    draw = one(draw, '(bind hover17S (and mouseValid (or pressClick',
               '(bind hover17S (and mouseValid (not (or (`self.Flow17S`) (`self.Panels17S`) (`self.Capture17S`) (`self.AtlasDemo17S`))) (or pressClick')
    # In page 3 the same pulse was used both for "Back" and "activate slot".
    # Keep Back out of the slot handler entirely, even over overwrite dialogs.
    draw = one(draw, '(if (== (`self.MenuTab`) 4)\n      (set `self.MenuPage` 3) (set `self.MenuPulse` false)',
               '(if (and (== (`self.MenuTab`) 4) (not (`self.MenuPulse`)))\n      (set `self.MenuPage` 3)')
    old = f'(if (and (== (`self.MenuPage`) 3) (not {BACK})) (set `self.MenuPulse` false))'
    draw = one(draw, old, f'(if (and (== (`self.MenuPage`) 3) (not (and pressClick {BACK}))) (set `self.MenuPulse` false))')
    # Pixel seams used to activate the previously highlighted button.
    for i in range(6):
        lo = 210 + i * 49
        hit = '(and mouseOK (>= pointerU -43.0) (< pointerU 339.0) (>= pointerV %d.0) (< pointerV %d.0))'
        draw = one(draw, hit % (lo, lo + 48), hit % (lo, lo + 49))
    # Do not let a click on "Apply" or "Save" fall through to a root action
    # if an earlier handler has already changed MenuPage this same frame.
    child = draw.index('    (if (and pressClick (!= (`self.MenuPage`) 4)')
    root = draw.index('    (if (== (`self.MenuPage`) 4)\n       (if hover17S', child)
    last = draw.index('    (set `self.LastPointerX17S` pointerU)', root)
    parent, actions = draw[root:last].rstrip(), draw[child:root].rstrip()
    if not parent.endswith(')') or any(t.count('(') != t.count(')') for t in (parent, actions)):
        raise ValueError('Unexpected pause handler scope')
    draw = draw[:child] + parent[:-1] + '\n      (else\n' + actions + '))\n' + draw[last:]
    # Read actual elapsed UI time even while world time is frozen. AtlasClock
    # is otherwise only updated while drawing the map, never on this page.
    anim = '(set `self.FocusAnim17S` (`KismetMathLibrary.Lerp` (`self.FocusAnim17S`) (`KismetMathLibrary.Conv_IntToDouble` (`self.Focus17S`)) 0.35))'
    draw = one(draw, anim, f'''(bind focusDt17S (`KismetMathLibrary.FClamp` (- {TIME} (`self.AtlasClock17S`)) 0.0 0.06))
       (set `self.FocusAnim17S` (`KismetMathLibrary.FInterpTo` (`self.FocusAnim17S`) (`KismetMathLibrary.Conv_IntToDouble` (`self.Focus17S`)) focusDt17S 21.0))
       (set `self.AtlasClock17S` {TIME})''')
    return draw


def audio(tick, draw):
    # Only the existing component owned by the HUD may resume. One owner (Tick)
    # handles the delay, not competing tick/render paths. First sample at zero.
    old = f'''    (if (and (not (`self.NavOpen`)) (> {PENDING} 0.0) (>= {TIME} {PENDING}))
       (set `self.Unmute17S` 0.0)
       (if (`KismetSystemLibrary.IsValid` {FM}) (`AudioComponent.SetPaused` {FM} false)))'''
    resume = f'''    (if (and (not (`self.NavOpen`)) (not (`GameplayStatics.IsGamePaused`))
             {OWNED} (> {PENDING} 0.0) (>= {TIME} {PENDING}))
       (set `self.MutedFM17S` false)
       (if (`KismetSystemLibrary.IsValid` {FM})
           (`AudioComponent.SetVolumeMultiplier` {FM} 0.0001)
           (`AudioComponent.SetPaused` {FM} false)
           (set `self.Unmute17S` {TIME})
           (else (set `self.Unmute17S` 0.0))))'''
    tick = one(tick, old, resume)
    draw = one(draw, old, '')
    # Rapid reopen before the deadline retains pending ownership. Invalidate
    # the old timer on every open. Release only after the launcher handoff.
    opening = draw[draw.index('             (set `self.MutedFM17S` false)'):
                   draw.index('             (`GameplayStatics.SaveGameToSlot`', draw.index('             (set `self.MutedFM17S` false)'))]
    if opening.count('`GameplayStatics.SetGamePaused` true') != 1 or opening.count('`AudioComponent.SetPaused`') != 1:
        raise ValueError('Unknown pause protocol')
    draw = one(draw, opening, f'''             (if (`KismetSystemLibrary.IsValid` {FM})
                (if (or {OWNED} (`AudioComponent.IsPlaying` {FM}))
                    (set `self.MutedFM17S` true)
                    (`AudioComponent.SetPaused` {FM} true))
                (else (set `self.MutedFM17S` false)))
             (set `self.Unmute17S` 0.0)
             (`GameplayStatics.SetGamePaused` true)
''')
    volume = f'(`AudioComponent.SetVolumeMultiplier` {FM} (* (`self.RadioGain17S`) (`self.Mix135`)))'
    release = f'''(if (and {OWNED} (`KismetSystemLibrary.IsValid` {FM}))
       {volume}
       (set `self.Unmute17S` (+ {TIME} 0.20)))'''
    draw = one(draw, release, f'''(if (and {OWNED} (not (`self.SlotRequest14`)) (`KismetSystemLibrary.IsValid` {FM}))
       (set `self.Unmute17S` (+ {TIME} 0.20))
       (else (set `self.MutedFM17S` false) (set `self.Unmute17S` 0.0)))''')
    fade = f'''(bind radioFade17S (`KismetMathLibrary.SelectFloat`
           (`KismetMathLibrary.FClamp` (/ (- {TIME} {PENDING}) 0.26) 0.0001 1.0)
           1.0 (> {PENDING} 0.0)))
        (`AudioComponent.SetVolumeMultiplier` {FM} (* (`self.RadioGain17S`) (`self.Mix135`) radioFade17S))
        (if (and (> {PENDING} 0.0) (>= radioFade17S 1.0)) (set `self.Unmute17S` 0.0))'''
    tick = one(tick, volume, fade)
    # Closing the process from the menu previously left a stale pause flag.
    quit_log = '(`KismetSystemLibrary.PrintString` "Nav.ExplicitQuit" false true)'
    draw = one(draw, quit_log, '(`GameplayStatics.DeleteGameInSlot` "UI17Pause" 0)\n                ' + quit_log)
    return tick, draw


def patch(source):
    begin, rest = source.split(TICK)
    tick, draw = rest.split(DRAW)
    tick, draw = audio(tick, controls(draw))
    # Tick stays enabled for display rollback, background FPS and audio. No
    # autosaves, vehicle, story or capture work when simulation is paused.
    pc = '(bind pc (`self.GetOwningPlayerController`))'
    tick = one(tick, pc, '(if (and (not (`self.NavOpen`)) (not (`GameplayStatics.IsGamePaused`)))\n ' + pc)
    end = tick.rindex(')')
    tick = tick[:end] + ')' + tick[end:]
    # Don't unpause a world owned by a different system.
    draw = one(draw, '(if (and pressMenu (not (or (`PlayerController.IsInputKeyDown`',
               '(if (and pressMenu (or (`self.NavOpen`) (not (`GameplayStatics.IsGamePaused`))) (not (or (`PlayerController.IsInputKeyDown`')
    result = begin + TICK + tick + DRAW + draw
    if set(re.findall(r'`self\.([^`]+)`', result)) != set(re.findall(r'`self\.([^`]+)`', source)):
        raise ValueError('Changed Blueprint members')
    return result
