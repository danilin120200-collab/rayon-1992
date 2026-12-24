"""Record native 17S UI with the game's own screenshot path, never the desktop."""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import time

WIDTH, HEIGHT = 1600, 900
PAGES = ("Play", "Home", "Pause", "Game", "Load", "Save", "Settings", "Map", "Confirm", "Loading")


def png_size(file):
    if file.stat().st_size < 60:
        return None
    with file.open("rb") as f:
        header = f.read(24)
        f.seek(-12, 2)
        tail = f.read()
    if not header.startswith(b"\x89PNG\r\n\x1a\n") or tail[4:8] != b"IEND":
        return None
    return struct.unpack(">II", header[16:24])


def make_movie(frames, output):
    """Wrap original game PNGs in a QuickTime video track without recompression."""
    def ints(*values):
        return struct.pack(">" + "I" * len(values), *values)

    def atom(name, body):
        return ints(8 + len(body)) + name.encode("ascii") + body

    if len(frames) < 2:
        raise ValueError("Too few game frames")
    if any(png_size(path) != (WIDTH, HEIGHT) for _, path in frames):
        raise ValueError("Invalid game screenshot")
    elapsed = [round((stamp - frames[0][0]) * 1000) for stamp, _ in frames]
    gaps = [b - a for a, b in zip(elapsed, elapsed[1:])]
    if min(gaps) <= 0:
        raise ValueError("Non-monotonic frame times")
    gaps.append(gaps[-1])
    duration = sum(gaps)
    files = [path for _, path in frames]
    sizes = [path.stat().st_size for path in files]
    ftyp = atom("ftyp", b"qt  " + ints(0) + b"qt  ")
    offsets = []
    pos = len(ftyp) + 8
    for size in sizes:
        offsets.append(pos)
        pos += size
    if pos >= 2**32:
        raise ValueError("Capture too large for 32-bit chunk offsets")
    matrix = ints(65536, 0, 0, 0, 65536, 0, 0, 0, 1 << 30)
    mvhd = atom("mvhd", ints(0, 0, 0, 1000, duration, 65536) + bytes(12) + matrix + bytes(24) + ints(2))
    tkhd = atom("tkhd", ints(7, 0, 0, 1, 0, duration) + bytes(16) + matrix + ints(WIDTH << 16, HEIGHT << 16))
    mdhd = atom("mdhd", ints(0, 0, 0, 1000, duration, 0))
    hdlr = atom("hdlr", ints(0) + b"mhlrvide" + bytes(12) + b"\x05Rayon")
    vmhd = atom("vmhd", ints(1, 0, 0))
    dinf = atom("dinf", atom("dref", ints(0, 1) + atom("url ", ints(1))))
    desc = atom("png ", ints(0, 1) + bytes(16) + struct.pack(">HH", WIDTH, HEIGHT)
                + ints(72 << 16, 72 << 16, 0) + b"\x00\x01" + bytes(32) + b"\x00\x20\xff\xff")
    stbl = atom("stbl",
                atom("stsd", ints(0, 1) + desc) +
                atom("stts", ints(0, len(gaps)) + b"".join(ints(1, g) for g in gaps)) +
                atom("stsc", ints(0, 1, 1, 1, 1)) +
                atom("stsz", ints(0, 0, len(files), *sizes)) +
                atom("stco", ints(0, len(files), *offsets)))
    mdia = atom("mdia", mdhd + hdlr + atom("minf", vmhd + dinf + stbl))
    with output.open("xb") as target:
        target.write(ftyp + ints(sum(sizes) + 8) + b"mdat")
        for path in files:
            with path.open("rb") as src:
                shutil.copyfileobj(src, target)
        target.write(atom("moov", mvhd + atom("trak", tkhd + mdia)))


def page_check(text, page, goal):
    matches = re.findall(r"17S\.Capture\.Page\.(\d+)(?:\.Goal\.(\d+))?", text)
    if len(matches) != 1 or int(matches[0][0]) != PAGES.index(page):
        raise ValueError(f"Expected page {page}. Check F9 diagnostic in capture.log")
    if goal is not None and matches[0][1] != str(int(goal)):
        raise ValueError("Unexpected waypoint state")


class Capture:
    def __init__(self, process, out, read_log):
        self.process, self.out, self.read = process, out, read_log
        self.window = None
        self.records, self.movie = [], []
        self.source = out / "profile/Saved/Screenshots/Windows"
        self.ui = ui = ctypes.WinDLL("user32")
        w = wintypes
        ui.GetForegroundWindow.restype = w.HWND
        ui.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
        ui.GetClientRect.argtypes = [w.HWND, ctypes.POINTER(w.RECT)]
        ui.ClientToScreen.argtypes = [w.HWND, ctypes.POINTER(w.POINT)]
        ui.IsIconic.argtypes = [w.HWND]
        ui.WindowFromPoint.argtypes = [w.POINT]
        ui.WindowFromPoint.restype = w.HWND
        ui.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        ui.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]

    def check(self, startup=False):
        if self.process.poll() is not None:
            raise RuntimeError("The game exited early")
        hwnd = self.ui.GetForegroundWindow()
        pid = wintypes.DWORD()
        self.ui.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value != self.process.pid or self.ui.IsIconic(hwnd) or (self.window and hwnd != self.window):
            if not self.window and startup:
                return False
            raise RuntimeError("Game lost focus, automation stopped")
        rect = wintypes.RECT()
        if not self.ui.GetClientRect(hwnd, ctypes.byref(rect)) or (rect.right, rect.bottom) != (WIDTH, HEIGHT):
            if not self.window and startup:
                return False
            raise RuntimeError("Expected a 1600x900 client area")
        self.window = hwnd
        return True

    def wait(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.check()
            time.sleep(.015)

    def ready(self, marker, offset=0):
        end = time.monotonic() + 180
        while time.monotonic() < end:
            if self.check(startup=True) and marker in self.read()[offset:]:
                self.wait(.45)
                return
            time.sleep(.04)
        raise TimeoutError("Missing game marker or focus: " + marker)

    def post(self, msg, wparam, lparam):
        self.check()
        if not self.ui.PostMessageW(self.window, msg, wparam, lparam):
            raise ctypes.WinError()

    def key(self, key):
        vk, scan = {"Esc": (27, 1), "F9": (120, 67), "Enter": (13, 28),
                    "1": (49, 2), "3": (51, 4), "7": (55, 8)}[key]
        bits = 1 | (scan << 16)
        self.post(0x100, vk, bits)
        self.wait(.017)
        self.post(0x101, vk, bits | 0xC0000000)

    def move(self, x, y, held=False):
        self.check()
        if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
            raise ValueError("Pointer outside game viewport")
        pos = wintypes.POINT(x, y)
        if not self.ui.ClientToScreen(self.window, ctypes.byref(pos)) or self.ui.WindowFromPoint(pos) != self.window:
            raise RuntimeError("Target point obscured or offscreen")
        if not self.ui.SetCursorPos(pos.x, pos.y):
            raise ctypes.WinError()
        self.post(0x200, int(held), x | y << 16)
        self.wait(.025)
        return (pos.x & 0xFFFF) | ((pos.y & 0xFFFF) << 16)

    def click(self, x, y, right=False, closing=False):
        self.move(x, y)
        self.post(0x204 if right else 0x201, 2 if right else 1, x | y << 16)
        self.wait(.05)
        self.post(0x205 if right else 0x202, 0, x | y << 16)
        if not closing:
            self.wait(.15)

    def wheel(self, delta):
        pos = self.move(800, 404)
        self.post(0x20A, (120 * delta & 0xFFFF) << 16, pos)

    def shot(self, name, page, goal=None, video=False):
        if not video:
            self.wait(.32)
        previous = set(self.source.glob("*.png"))
        start = len(self.read())
        self.key("F9")
        end = time.monotonic() + 6
        while time.monotonic() < end:
            self.check()
            fresh = set(self.source.glob("*.png")) - previous
            if len(fresh) > 1:
                raise RuntimeError("Ambiguous capture")
            if fresh:
                file = next(iter(fresh))
                try:
                    if png_size(file) == (WIDTH, HEIGHT):
                        break
                except PermissionError:
                    pass
            time.sleep(.01)
        else:
            raise TimeoutError("F9 did not create an intact game screenshot for " + name)
        stamp = time.perf_counter()
        page_check(self.read()[start:], page, goal)
        if video:
            self.movie.append((stamp, file))
        self.records.append({"name": name, "page": page, "goal": goal, "time_s": stamp - self.started,
                             "path": str(file.relative_to(self.out)), "sha256": hashlib.sha256(file.read_bytes()).hexdigest()})
        (self.out / "frames.json").write_text(json.dumps(self.records, indent=2), encoding="utf-8")
        if not video:
            shutil.copyfile(file, self.out / (name + ".png"))

    def atlas(self):
        def frame(name, goal=True):
            self.shot(name, "Map", goal, True)
        frame("overview", False)
        self.click(869, 397)
        frame("route")
        for n in range(5):
            self.wheel(1)
            frame(f"zoom-{n}")
            frame(f"settle-{n}")
        self.move(790, 415)
        self.post(0x201, 1, 790 | 415 << 16)
        self.wait(.045)
        for n in range(1, 16):
            self.move(790 - n * 19, 415 + n * 4, True)
            frame(f"drag-{n}")
        self.post(0x202, 0, 505 | 475 << 16)
        self.click(1350, 107)
        frame("centre")
        self.click(700, 420, right=True)
        frame("clear", False)
        for n in range(5):
            self.wheel(-1)
            frame(f"wide-{n}", False)
        self.click(847, 386)
        frame("second-route")
        self.wait(.35)
        frame("end")
        if len({r["sha256"] for r in self.records if r["name"].startswith("drag-")}) < 3:
            raise RuntimeError("No visible change during drag")
        make_movie(self.movie, self.out / "Map.mov")

    def roundtrip(self):
        from qa import read_limits
        # Only the disposable profile with the verified F9 screenshots can reach this point.
        self.click(240, 579)
        self.click(1080, 396)
        for key in ("1", "3", "7", "Enter"):
            self.key(key)
        self.click(184, 814)
        profile = self.out / "profile/Saved/Config/Windows/GameUserSettings.ini"
        if not profile.is_file() or read_limits(profile)[0] != 137:
            raise RuntimeError("Hand-entered FPS was not saved to the test profile")
        self.shot("17-Edited", "Settings")
        self.key("Esc")
        self.wait(.2)
        self.click(232, 460)
        self.click(203, 315)
        self.shot("18-BeforeSave", "Save")
        slot = self.out / "profile/Saved/SaveGames/RayonSlot1.sav"
        if slot.exists():
            raise RuntimeError("Unexpected occupied test slot")
        self.click(422, 316)
        self.shot("19-ConfirmSave", "Confirm")
        self.click(764, 530)
        self.ready("Slot14.Saved.RayonSlot1")
        if not slot.is_file() or slot.stat().st_size == 0:
            raise RuntimeError("No save file in the test profile")
        self.shot("20-Saved", "Save")
        self.click(196, 803)
        self.click(205, 400)
        self.shot("21-Load", "Load")
        offset = len(self.read())
        self.click(422, 316)
        self.ready("World15.Visible", offset)
        text = self.read()[offset:]
        if "Slot14.Restored.1" not in text or not re.search(r"17S\.Limit t\.MaxFPS=137\b", text):
            raise RuntimeError("Reloaded map did not confirm slot and FPS")
        self.key("Esc")
        self.shot("22-Reloaded", "Pause")
        self.click(234, 639)
        self.shot("23-ReturnHome", "Confirm")
        offset = len(self.read())
        self.click(764, 530)
        self.ready("17S.Menu.Ready", offset)
        self.shot("24-Home", "Home")

    def record(self, roundtrip=False):
        self.started = time.perf_counter()
        self.ready("17S.Menu.Ready")
        self.shot("01-Main", "Home")
        self.click(241, 578)
        for i, tab in enumerate(("Screen", "Graphics", "Sound", "Input", "Interface")):
            self.click(172 + 283 * i, 186)
            self.shot(f"0{i+2}-{tab}", "Settings")
            if i in (1, 3):
                for _ in range(7):
                    self.wheel(-1)
                self.shot(f"0{i+2}-{tab}-more", "Settings")
        self.key("Esc")
        self.wait(.3)
        self.click(230, 461)
        self.ready("World15.Visible")
        self.key("Esc")
        self.shot("07-Pause", "Pause")
        self.click(241, 578)
        self.shot("07-Settings", "Settings")
        self.key("Esc")
        self.wait(.25)
        self.click(232, 460)
        self.shot("08-Game", "Game")
        self.click(203, 315)
        self.shot("09-Save", "Save")
        self.click(196, 803)
        self.wait(.1)
        self.click(205, 400)
        self.shot("10-Load", "Load")
        self.click(196, 803)
        self.wait(.1)
        self.click(175, 699)
        self.shot("11-Return", "Pause")
        self.click(238, 519)
        self.shot("12-Map", "Map", False)
        self.atlas()
        self.shot("13-Route", "Map", True)
        self.key("Esc")
        self.shot("14-Back", "Pause")
        self.click(238, 519)
        self.shot("15-Reopen", "Map", True)
        self.key("Esc")
        self.wait(.2)
        if roundtrip:
            self.roundtrip()
        self.click(224, 639 if roundtrip else 702)
        self.shot("25-Quit" if roundtrip else "16-Quit", "Confirm")
        self.click(764, 530, closing=True)


def run(build, out, roundtrip=False):
    if sys.platform != "win32":
        raise RuntimeError("Requires Windows and a native Win64 Development package")
    from qa import avoid_overlap, dump, log_data, packaged_files, read_text, windows_args
    exe, _, native = packaged_files(build)
    if not native or out == build or build in out.parents:
        raise ValueError("Use a native build and a fresh output directory outside the package")
    avoid_overlap()
    ctypes.WinDLL("user32").SetProcessDPIAware()
    out.mkdir(parents=True, exist_ok=False)
    user = out / "profile"
    user.mkdir()
    log = out / "capture.log"
    cmd = [exe, "/Engine/Maps/Entry", "-RayonCapture", "-windowed", "-ResX=1600", "-ResY=900",
           "-dx11", "-NoSteam", "-nosplash", "-ForceLogFlush", f"-abslog={log}", f"-UserDir={user}"]
    def read():
        try:
            return read_text(log)
        except (FileNotFoundError, PermissionError):
            return ""
    with subprocess.Popen(windows_args(cmd), cwd=exe.parent) as game:
        try:
            Capture(game, out, read).record(roundtrip)
            game.wait(timeout=45)
        finally:
            if game.poll() is None:
                game.terminate()
            report = log_data(read())
            dump(out / "capture-report.json", report)
    if game.returncode or not report["clean_exit"] or report["error_lines"]:
        raise RuntimeError("Inspect capture.log and capture-report.json")
    print(out / "frames.json", out / "Map.mov")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--roundtrip", action="store_true", help="Save and restore in a fresh test profile")
    args = parser.parse_args()
    try:
        run(args.build.resolve(), args.output.resolve(), args.roundtrip)
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as err:
        sys.exit(str(err))
