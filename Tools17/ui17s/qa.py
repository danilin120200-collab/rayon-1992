"""Packaged Rayon 1992 diagnostics. Python 3.10+, no pip or editor needed.

See qa.md. The UE tests run in disposable profiles, independently of the launcher.
"""
import argparse
import configparser
import csv
import datetime
import hashlib
import io
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import statistics
import subprocess
import sys
import time

# These are emitted by BP_BlockHUD in SourceArt/Block16.dsl.
READY = "World15.Visible"
MENU = "17S.Menu.Ready"
TIME = re.compile(r"\[(\d{4}\.\d\d\.\d\d-\d\d\.\d\d\.\d\d:\d{3})\]")
NATIVE_MENU = re.compile(r"\bLog\w+:\s*(?:Display:\s*)?17S\.Menu\.Ready\b")
CHECKS = {
    "MenuProbe": ([MENU], 0),
    "Bench": (["Test.Complete"], 0),
    "Menu": (["Nav.Open", "Nav.TimeFrozen", "Nav.Resume", "Video.Saved", "Test.Menu"], 8),
    "Reload": (["Video.Restored", "Test.QualityRestored", "Test.Reload"], 0),
    "Way": (["Nav.Open", "Way.Set", "Way.Clear", "Nav.TimeFrozen", "Nav.Resume", "Test.Way"], 9),
    "Way134": (["Nav.Open", "Way.Set", "Way.Clear", "Nav.TimeFrozen", "Nav.Resume", "Test.Way134"], 9),
    "Saves14": (["Slot14.Travel"], 5),
}
QUERY = ("t.MaxFPS,r.VSync,r.ScreenPercentage,r.AntiAliasingMethod,r.FXAA.Quality,"
         "r.TemporalAA.Quality,r.MotionBlurQuality,r.Streaming.PoolSize,r.SSR.Quality")
BP = re.compile(r"LogBlueprintUserMessages:\s*(?:(?:Display|Log):\s*)?(?:\[[^\]]+\]\s*)?([\w.]+)\s*$")
WARN = re.compile(r"\b(?:Log\w+|[\w.]+):\s*(?:Warning|Error|Fatal):|"
                  r"Message (?:dialog|box) (?:closed|opened)|known issues with graphics driver|"
                  r"Fatal error:|Assertion failed|Accessed None|Failed to load /Game/|"
                  r"r\.PostProcessAAQuality.*(?:deprecat|obsolete)", re.I)
ERROR = re.compile(r":\s*(?:Error|Fatal):|Fatal error:|Assertion failed|Accessed None|"
                   r"Failed to load /Game/|LogScript: Warning", re.I)
CVAR = re.compile(r"\b(" + "|".join(map(re.escape, QUERY.split(","))) +
                  r""")\s*=\s*["']?(-?\d+(?:\.\d+)?)""", re.I)
HW = re.compile(r"Log(?:D3D\w*|RHI|Init|Windows):.*(?:driver version|driver date|adapter name|"
                r"chosen .*adapter|using .*RHI|using .*Shader|GPU Device|GPU Brand|CPU Brand|"
                r"OS: |Engine Version:|feature level|shader model|DirectX version|D3D\d+ adapter:)", re.I)


def read_text(path):
    b = path.read_bytes()
    return b.decode("utf-16" if b.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig",
                    errors="replace")


def log_data(text):
    """Keep verbatim warning lines with source locations. Never match command echoes as proof."""
    markers, cvars, warnings, failures, hardware = [], {}, [], [], []
    phase = {}
    for n, line in enumerate(text.splitlines(), start=1):
        if NATIVE_MENU.search(line):
            markers.append(MENU)
        if m := BP.search(line):
            marker = m[1]
            if marker.startswith(("Test.", "Video.", "Nav.", "Way.", "Slot14.", "Block.", "World15.", "17S.Boot.", "17S.Index.")):
                markers.append(marker)
            if marker.startswith(("17S.Boot.", "Block.Ready", "Slot14.Restored.", READY)) and (ts := TIME.search(line)):
                phase.setdefault(marker, datetime.datetime.strptime(ts[1], "%Y.%m.%d-%H.%M.%S:%f"))
        if WARN.search(line):
            warnings.append({"line": n, "text": line})
            if ERROR.search(line):
                failures.append(n)
        if HW.search(line):
            hardware.append(line)
        # Exclude echoed arguments, priority collisions and attempted config writes.
        if not re.search(r"Command Line:|Set CVar|Warning|ExecCmds|Applying CVar", line, re.I):
            for m in CVAR.finditer(line):
                cvars[m[1].lower()] = float(m[2])
    boot = phase.get("17S.Boot.Begin")
    offsets = {k: round((t - boot).total_seconds(), 3) for k, t in phase.items()} if boot else {}
    return {"events": markers, "boot_offsets_s": offsets,
            "clean_exit": bool(re.search(r"LogExit: Exiting\b|Log file closed,", text)),
            "hardware": list(dict.fromkeys(hardware)), "cvars": cvars, "warnings": warnings,
            "error_lines": failures,
            "fixed_step": bool(re.search(r"(?im)Command Line:.*?\s-(?:benchmark\b|UseFixedTimeStep\b|fps=)", text))}


def frame_data(text):
    """Read UE csvprofile's FrameTime, in ms. Do not mix in GameThread or GPUTime."""
    rows = list(csv.reader(io.StringIO(text)))
    if re.search(r"(?:[\s,\"]|^)-(benchmark\b|fps=|usefixedtimestep\b)", text, re.I):
        raise ValueError("Fixed-step CSV cannot verify frame limits")
    headers = [i for i, row in enumerate(rows) if "frametime" in [s.strip().lower() for s in row]]
    if len(headers) != 2 or headers[0] != 0 or headers[-1] != len(rows)-2:
        raise ValueError("Incomplete UE CSV capture, expected FrameTime headers and metadata")
    # UE can repeat/finalize its header at the end and append a metadata record.
    col = [s.strip().lower() for s in rows[headers[-1]]].index("frametime")
    samples = []
    for n, row in enumerate(rows[1:headers[-1]], start=2):
        try:
            ms = float(row[col])
        except (ValueError, IndexError):
            raise ValueError(f"Bad FrameTime at CSV row {n}") from None
        if not math.isfinite(ms) or ms <= 0:
            raise ValueError(f"Invalid frame duration at CSV row {n}")
        samples.append(ms)
    if not samples:
        raise ValueError("No frame durations")
    count = len(samples)
    ordered = sorted(samples)
    slow = ordered[-math.ceil(count * .01):]
    return {"frames": count, "seconds": round(sum(samples) / 1000, 4),
            "fps": round(1000 / statistics.mean(samples), 3),
            "low_1pct_fps": round(1000 / statistics.mean(slow), 3),
            "median_ms": round(statistics.median(samples), 3),
            "p99_ms": round(ordered[math.ceil(count * .99) - 1], 3),
            "max_ms": max(samples), "over_50ms": sum(ms > 50 for ms in samples)}


def limit_result(data, cap, sync):
    if data["fixed_step"]:
        raise ValueError("Fixed-step data cannot verify frame limits")
    stats = data["frames"]
    if stats["seconds"] < 5 or stats["frames"] < 100:
        return "too_short"
    if data["cvars"].get("t.maxfps") != cap or data["cvars"].get("r.vsync") != sync:
        return "setting_unconfirmed"
    if not cap:
        return "baseline"
    # Average FPS alone can hide a disabled limiter on a GPU-bound scene.
    if stats["fps"] > cap * 1.03 or stats["median_ms"] < 1000 / (cap * 1.03):
        return "above_cap"
    if stats["fps"] < cap * .95:
        return "below_target_inconclusive"
    return "near_target"


def plan(suite, runs, native=False):
    if suite == "menu" and not native:
        raise ValueError("MenuProbe requires the native Win64 build")
    if suite in ("timing", "all"):
        for i in range(runs):
            yield f"timing-{i+1}", "Bench", None
    if native and suite in ("menu", "all"):
        for i in range(runs):
            yield f"menu-{i+1}", "MenuProbe", None
    if suite in ("limits", "all"):
        for sync in (0, 1):
            for cap in (0, 30, 60, 100, 144):
                yield f"fps-{cap}-vsync-{sync}", "Bench", (cap, sync)
    if suite in ("ui", "all"):
        for route in ("Menu", "Reload", "Way", "Way134", "Saves14"):
            yield route, route, None
    if suite in ("trace", "all"):
        yield "trace", "Bench", None


def packaged_files(root):
    candidates = []
    for base in (root / "Game", root):
        project = base / "Rayon1992"
        paks = sorted((project / "Content/Paks").glob("*.pak"))
        if not paks:
            continue
        for exe, native in ((project / "Binaries/Win64/Rayon1992.exe", True),
                            (project / "Binaries/Win64/Rayon1992-Win64-Development.exe", True),
                            (base / "Engine/Binaries/Win64/UnrealGame.exe", False)):
            if exe.is_file():
                candidates.append((exe, paks[0], native))
    if len(candidates) != 1:
        raise ValueError("Expected one packaged Development executable and a PAK")
    return candidates[0]


def arguments(route, user, log, slot=None, limit=None, trace=None, native=False):
    menu = route == "MenuProbe"
    first = "/Engine/Maps/Entry" if menu else "/Game/Street/Block"
    cmd = [first if native else "../../../Rayon1992/Rayon1992.uproject", "-dx11", "-nosplash", "-NoSteam",
           "-windowed", "-ResX=1280", "-ResY=720", "-Rayon" + route,
           "-UserDir=" + str(user), "-abslog=" + str(log)]
    if menu:
        return [*cmd, "-ForceLogFlush"]
    if slot is not None:
        cmd.extend(["-RayonContinue", "-RayonSlot" + str(slot)])
    else:
        cmd.append("-RayonNew")
    if route == "Bench":
        cmd.append("-RayonPreset2")
    if trace is not None:
        cmd.extend(["-NoTraceServer", "-trace=default,loadtime,assetloadtime,file,task",
                    "-statnamedevents", "-tracefile=" + str(trace)])
    if route == "Bench" and limit is None:
        cmd.append("-ForceLogFlush")
    prefix = "" if native or limit is None else f"t.MaxFPS {limit[0]},r.VSync {limit[1]},"
    cmd.append("-ExecCmds=" + prefix + QUERY)
    return cmd


def seed_limits(user, limit):
    profile = user / "Saved/Config/Windows/GameUserSettings.ini"
    profile.parent.mkdir(parents=True, exist_ok=True)
    with profile.open("x", encoding="utf-8") as f:
        f.write("[/Script/Engine.GameUserSettings]\nVersion=5\n")
        f.write(f"[Rayon17S]\nGameFPS={limit[0]}\nSync={limit[1]}\n")
    return profile


def read_limits(profile):
    cfg = configparser.ConfigParser(interpolation=None, strict=False, allow_no_value=True)
    cfg.read_string(read_text(profile))
    return cfg.getint("Rayon17S", "GameFPS"), cfg.getint("Rayon17S", "Sync")


def windows_args(argv):
    # Quote only the value of UE flags, in particular -ExecCmds and -UserDir.
    def quote(arg):
        if arg.startswith("-") and "=" in arg:
            flag, value = arg.split("=", 1)
            return flag + "=" + subprocess.list2cmdline([value])
        return subprocess.list2cmdline([arg])
    return " ".join(quote(str(arg)) for arg in argv)


def game_dialogs(pid):
    """Look only at visible standard message boxes of this child. Never dismiss them."""
    import ctypes as c
    from ctypes import wintypes as w
    ui = c.WinDLL("user32")
    enum_proc = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    ui.EnumWindows.argtypes = [enum_proc, w.LPARAM]
    ui.EnumChildWindows.argtypes = [w.HWND, enum_proc, w.LPARAM]
    ui.GetWindowThreadProcessId.argtypes = [w.HWND, c.POINTER(w.DWORD)]
    ui.IsWindowVisible.argtypes = [w.HWND]
    ui.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, c.c_int]
    ui.SendMessageTimeoutW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM,
                                       w.UINT, w.UINT, c.POINTER(c.c_size_t)]
    texts = []

    def class_name(hwnd):
        buf = c.create_unicode_buffer(128)
        ui.GetClassNameW(hwnd, buf, len(buf))
        return buf.value

    @enum_proc
    def read(hwnd, _):
        if class_name(hwnd) in ("Static", "#32770"):
            buf = c.create_unicode_buffer(8192)
            n = c.c_size_t()
            # WM_GETTEXT, SMTO_ABORTIFHUNG. Cross-process GetWindowText misses child controls.
            if ui.SendMessageTimeoutW(hwnd, 13, len(buf), c.addressof(buf), 2, 80, c.byref(n)) and n.value:
                texts.append(buf.value)
        return True

    @enum_proc
    def visit(hwnd, _):
        owner = w.DWORD()
        ui.GetWindowThreadProcessId(hwnd, c.byref(owner))
        if owner.value == pid and ui.IsWindowVisible(hwnd) and class_name(hwnd) == "#32770":
            read(hwnd, 0)
            ui.EnumChildWindows(hwnd, read, 0)
        return True

    ui.EnumWindows(visit, 0)
    return texts


def run_game(exe, args, log, timeout, dialogs):
    """Wall time until a flushed gameplay marker. Do not wait for game exit to time loading."""
    started = time.perf_counter()
    visible = None
    position = 0
    pending = b""
    next_dialog_check = started + .2
    menu = "-RayonMenuProbe" in args
    with subprocess.Popen(windows_args([exe, *args]), cwd=exe.parent) as proc:
        try:
            while True:
                exited = proc.poll() is not None
                if time.perf_counter() - started > timeout:
                    raise TimeoutError(f"{exe.name} did not exit within {timeout}s. Inspect {log}")
                if visible is None and "-ForceLogFlush" in args:
                    try:
                        with log.open("rb") as f:
                            f.seek(position)
                            buf = f.read()
                            position = f.tell()
                    except (FileNotFoundError, PermissionError):
                        buf = b""
                    lines = (pending + buf.replace(b"\0", b"")).split(b"\n")
                    pending = lines.pop()
                    for s in lines:
                        line = s.decode("utf8", "replace")
                        bp = BP.search(line)
                        arrived = NATIVE_MENU.search(line) if menu else (bp and bp[1] == READY)
                        if arrived:
                            visible = round(time.perf_counter() - started, 4)
                            break
                if exited:
                    break
                if time.perf_counter() >= next_dialog_check:
                    for message in game_dialogs(proc.pid):
                        if message not in dialogs:
                            dialogs.append(message)
                    next_dialog_check = time.perf_counter() + .5
                time.sleep(.02 if visible is None and "-ForceLogFlush" in args else .1)
        except BaseException:
            if proc.poll() is None:
                proc.terminate()  # only this disposable test child
            raise
        return visible, proc.returncode


def check_run(data, route, slot):
    events = data["events"]
    expected = ([] if route == "MenuProbe" else ["Block.Ready", READY]) + CHECKS[route][0]
    if route == "MenuProbe" and ("Block.Ready" in events or READY in events):
        raise ValueError("Gameplay map initialized during menu probe")
    if data["dialogs"]:
        raise ValueError("Inspect native game dialog, measurements are invalid")
    if slot is not None:
        restored = f"Slot14.Restored.{slot}"
        expected.append(restored)
        if restored in events and READY in events and events.index(restored) >= events.index(READY):
            raise ValueError("The first visible world did not restore the requested slot")
    missing = [k for k in expected if k not in events]
    if missing:
        raise ValueError("Missing game markers: " + ", ".join(missing))
    if route == "Saves14":
        saved = {k[-1] for k in events if re.fullmatch(r"Slot14\.Saved\.RayonSlot[1-5]", k)}
        if not any(f"Slot14.Restored.{n}" in events for n in saved):
            raise ValueError("No manual slot was both saved and restored")
    if route.startswith("Way") and not (events.count("Nav.Open") >= 2 and
                                          events.count("Nav.Resume") >= 2 and
                                          events.index("Way.Set") < events.index("Way.Clear")):
        raise ValueError("Map was not reopened or waypoint not added/removed")
    if "Nav.PauseDrift" in events or "Video.SaveFailed" in events or data["error_lines"]:
        raise ValueError("Game diagnostics report a failure")
    if not data["clean_exit"] or data["exit_code"] != 0:
        raise ValueError("Unclean game exit")
    if len(data["screens"]) < CHECKS[route][1]:
        raise ValueError(f"Expected {CHECKS[route][1]} screenshots for {route}")


def export_timers(exe, trace):
    out = trace.with_suffix(".csv")
    cmd = [exe, f"-OpenTraceFile={trace}", "-AutoQuit", "-NoUI", "-NoTraceServer", "-NullRHI",
           f"-ExecOnAnalysisCompleteCmd=TimingInsights.ExportTimerStatistics {out}",
           f"-abslog={trace.with_suffix('.insights.log')}", f"-UserDir={trace.parent / 'insights'}"]
    subprocess.run(windows_args(cmd), cwd=exe.parent, check=True, timeout=300)
    if not out.is_file() or len(read_text(out).splitlines()) < 2:
        raise ValueError("Unreal Insights exported no timer statistics")


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(path):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
        return h.hexdigest()


def avoid_overlap():
    # 17R had a second UnrealGame.exe invalidate the first FPS sample.
    tool = Path(os.environ["SystemRoot"]) / "System32/tasklist.exe"
    result = subprocess.run([str(tool), "/FO", "CSV", "/NH"], capture_output=True, check=True)
    if any(row and row[0].lower() in {"unrealgame.exe", "rayon1992.exe", "rayon1992-win64-development.exe"}
           for row in csv.reader(io.StringIO(result.stdout.decode("ascii", "ignore")))):
        raise RuntimeError("Another game process is running. No benchmark was launched.")


def run(a):
    if sys.platform != "win32":
        raise RuntimeError("Run requires the unpacked Windows development build on Windows")
    root, out = a.build.resolve(), a.output.resolve()
    exe, pak, native = packaged_files(root)
    if root == out or root in out.parents:
        raise ValueError("Use a new results directory outside the installed build")
    if a.suite in ("trace", "all") and not re.fullmatch(r"[!-~]+", str(out)):
        raise ValueError("Use a local ASCII output path without spaces for Insights, e.g. D:\\RayonQA\\S")
    if a.insights and not a.insights.is_file():
        raise FileNotFoundError(a.insights)
    if a.timeout < 1:
        raise ValueError("Timeout must be positive")
    if a.suite == "menu" and not native:
        raise ValueError("Native build required for MenuProbe")
    slot = None
    if a.save:
        match = re.fullmatch(r"RayonSlot([0-5])\.sav", a.save.name, re.I)
        if not match or not a.save.is_file() or a.suite not in ("timing", "trace", "all"):
            raise ValueError("Use an existing RayonSlot0..5.sav with timing, trace or all")
        slot = int(match[1])
    out.mkdir(parents=True, exist_ok=False)
    report = {"version": 1, "build": str(root), "native": native, "protocol": {"platform": platform.platform(),
              "preset_flag": None if a.suite == "menu" else 2, "mode": "1280x720 windowed DX11",
              "save_slot": slot, "save_sha256": sha256(a.save) if a.save else None,
              "first": "cold_operator_attested" if a.cold_first else "first_cache_unknown"},
              "runs": {}}
    for name, route, limit in plan(a.suite, a.runs, native):
        avoid_overlap()
        print(name, flush=True)
        case = out / name
        case.mkdir()
        user = out / ("Menu" if route == "Reload" else name) / "profile"
        user.mkdir(exist_ok=(route == "Reload"))
        target = slot if name.startswith("timing-") or name == "trace" else None
        if target is not None:
            saves = user / "Saved/SaveGames"
            saves.mkdir(parents=True)
            copy = saves / f"RayonSlot{target}.sav"
            shutil.copyfile(a.save, copy)
            if sha256(copy) != report["protocol"]["save_sha256"]:
                raise ValueError("Save changed during the session")
        log = case / "runtime.log"
        trace = case / "assets.utrace" if name == "trace" else None
        args = arguments(route, user, log, target, limit, trace, native)
        data = {"args": args, "route": route, "ok": False, "dialogs": []}
        report["runs"][name] = data
        try:
            if limit and native:
                profile = seed_limits(user, limit)
                data["profile_before"] = read_limits(profile)
            data["visible_s"], data["exit_code"] = run_game(exe, args, log, a.timeout, data["dialogs"])
            data.update(log_data(read_text(log)))
            data["screens"] = [str(p.relative_to(out)) for p in sorted((user / "Saved/Screenshots/Windows").glob("*.png"))
                               if p.stat().st_size > 100] if route != "Reload" else []
            check_run(data, route, target)
            if name.startswith(("timing-", "menu-")) and data["visible_s"] is None:
                raise ValueError("No live arrival time for the requested marker")
            if limit:
                if native:
                    data["profile_after"] = read_limits(profile)
                    if data["profile_after"] != limit:
                        raise ValueError("Unexpected GameFPS or Sync after process exit")
                csvs = list((user / "Saved/Profiling/CSV").glob("*.csv"))
                if len(csvs) != 1:
                    raise ValueError(f"Expected one fresh CSV profile, found {len(csvs)}")
                data["frames"] = frame_data(read_text(csvs[0]))
                data["cap_result"] = limit_result(data, *limit)
                if data["cap_result"] in ("above_cap", "too_short", "setting_unconfirmed"):
                    raise ValueError(data["cap_result"])
            if trace:
                if not trace.is_file() or not trace.stat().st_size:
                    raise ValueError("No Unreal Insights trace")
                data["trace_bytes"] = trace.stat().st_size
                if a.insights:
                    export_timers(a.insights.resolve(), trace)
            data["ok"] = True
        except (OSError, ValueError, subprocess.SubprocessError, configparser.Error) as err:
            data["error"] = str(err)
            if log.is_file() and "events" not in data:
                data.update(log_data(read_text(log)))
            print("  FAILED:", err, file=sys.stderr)
        dump(out / "summary.json", report)
        if "exit_code" not in data or data["dialogs"]:
            break
    # Reading the PAK before the first launch would warm up the OS file cache.
    report["pak_sha256"] = {p.name: sha256(p) for p in sorted(pak.parent.glob("*.pak"))}
    report["exe_sha256"] = sha256(exe)
    dump(out / "summary.json", report)
    print(out / "summary.json")
    return int(any(not item["ok"] for item in report["runs"].values()))


def compare(before, after, menu=False):
    if before["version"] != after["version"] or before["protocol"] != after["protocol"]:
        raise ValueError("Match OS, viewport, preset, save and cache protocol before comparing")
    def times(report):
        prefix = "menu-" if menu else "timing-"
        if menu and "timing-1" in report["runs"]:
            raise ValueError("Use --suite menu for comparable menu launches")
        items = [case for name, case in report["runs"].items() if name.startswith(prefix)]
        if len(items) < 2 or any(not item["ok"] or not item["visible_s"] for item in items):
            raise ValueError("Need a first and at least one successful repeat per build")
        return items[0]["visible_s"], statistics.median(c["visible_s"] for c in items[1:]), len(items)
    first, repeat, count = times(before)
    newfirst, newrepeat, newcount = times(after)
    if count != newcount:
        raise ValueError("Compare equal numbers of runs")
    return {"unit": "seconds until " + (MENU if menu else READY), "protocol": before["protocol"],
            "runs_per_build": count, "same_pak": before["pak_sha256"] == after["pak_sha256"],
            "first": {"before": first, "after": newfirst, "delta": round(newfirst-first, 4)},
            "repeat_median": {"before": repeat, "after": newrepeat, "delta": round(newrepeat-repeat, 4)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="action", required=True)
    live = cmd.add_parser("run")
    live.add_argument("build", type=Path)
    live.add_argument("output", type=Path)
    live.add_argument("--suite", choices=["timing", "menu", "limits", "ui", "trace", "all"], default="timing")
    live.add_argument("--runs", type=int, choices=range(2, 11), default=4)
    live.add_argument("--timeout", type=int, default=240)
    live.add_argument("--save", type=Path)
    live.add_argument("--cold-first", action="store_true", help="Attest a true cold boot; does not evict caches")
    live.add_argument("--insights", type=Path)
    old = cmd.add_parser("parse")
    old.add_argument("log", type=Path)
    old.add_argument("--csv", type=Path)
    comp = cmd.add_parser("compare")
    comp.add_argument("before", type=Path)
    comp.add_argument("after", type=Path)
    comp.add_argument("--menu", action="store_true")
    a = parser.parse_args()
    if a.action == "run":
        return run(a)
    if a.action == "parse":
        data = log_data(read_text(a.log))
        if a.csv:
            if data["fixed_step"]:
                raise ValueError("No real FPS from fixed-step runs")
            data["frames"] = frame_data(read_text(a.csv))
    else:
        data = compare(*(json.loads(read_text(p / "summary.json")) for p in (a.before, a.after)), menu=a.menu)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        sys.exit(str(exc))
