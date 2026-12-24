"""Synthetic fixtures only. No timing here comes from a game run."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch


def module(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


qa = module("qa")
audio = module("qa_audio")
capture17 = module("qa_capture")


def capture(rows, cmd="-RayonBench"):
    return "EVENTS,FrameTime\n" + rows + "EVENTS,FrameTime\n[Metadata],commandline," + cmd + "\n"


def valid(events):
    return {"dialogs": [], "events": events, "exit_code": 0, "clean_exit": True,
            "screens": list(range(9)), "error_lines": []}


class Diagnostics(unittest.TestCase):
    def test_log(self):
        text = """
LogInit: Command Line: -RayonBench -ExecCmds="t.MaxFPS=137"
[2026.12.24-00.00.00:123][  0]LogBlueprintUserMessages: [BP_BlockHUD_C_0] 17S.Boot.Begin
[2026.12.24-00.00.01:134][  1]LogBlueprintUserMessages: [BP_BlockHUD_C_0] 17S.Index.Batch.0.10
[2026.12.24-00.00.02:134][  1]LogBlueprintUserMessages: [BP_BlockHUD_C_0] World15.Visible
LogConsoleManager: Warning: r.PostProcessAAQuality is deprecated
LogD3D11RHI: Driver Version: 31
LogGame: Display: 17S.Limit t.MaxFPS=100 r.VSync=1
LogExit: Exiting
"""
        data = qa.log_data(text)
        self.assertTrue(data["clean_exit"])
        self.assertFalse(data["fixed_step"])
        self.assertEqual(data["events"], ["17S.Boot.Begin", "17S.Index.Batch.0.10", qa.READY])
        self.assertEqual(data["boot_offsets_s"][qa.READY], 2.011)
        self.assertEqual(data["cvars"], {"t.maxfps": 100., "r.vsync": 1.})
        self.assertIn("Driver Version", data["hardware"][0])
        self.assertEqual(data["warnings"][0]["line"], 6)
        self.assertFalse(data["error_lines"])

    def test_unreliable_output(self):
        data = qa.log_data("LogInit: Command Line: -benchmark -fps=30 -ExecCmds=World15.Visible\n"
                           "LogScript: Warning: Accessed None\nLogInit: Warning: t.MaxFPS=25\n")
        self.assertTrue(data["fixed_step"])
        self.assertFalse(data["clean_exit"])
        self.assertEqual(data["error_lines"], [2])
        self.assertFalse(data["cvars"])
        self.assertFalse(data["events"])

    def test_csv_math(self):
        frames = qa.frame_data(capture(",10\n" * 99 + ",60\n"))
        self.assertEqual(frames["frames"], 100)
        self.assertEqual(frames["fps"], 95.238)
        self.assertEqual(frames["low_1pct_fps"], 16.667)
        self.assertEqual(frames["over_50ms"], 1)
        self.assertEqual(frames["p99_ms"], 10)

    def test_no_fake_data(self):
        for text in ("", "EVENTS,FrameTime\n,16\n", capture(",10\n", "-RayonBench -fps=30"),
                     capture(",10\n", "-x -benchmark"), capture(",nan\n"), capture(",0\n"),
                     capture(",\n"), capture(",bad\n")):
            with self.assertRaises(ValueError, msg=text):
                qa.frame_data(text)

    def test_fps(self):
        d = {"fixed_step": False, "frames": qa.frame_data(capture(",10\n" * 600)),
             "cvars": {"t.maxfps": 100, "r.vsync": 0}}
        self.assertEqual(qa.limit_result(d, 100, 0), "near_target")
        self.assertEqual(qa.limit_result(d, 100, 1), "setting_unconfirmed")
        d["cvars"]["t.maxfps"] = 144
        self.assertEqual(qa.limit_result(d, 144, 0), "below_target_inconclusive")
        d["cvars"]["t.maxfps"] = 60
        self.assertEqual(qa.limit_result(d, 60, 0), "above_cap")

    def test_limit_flags(self):
        self.assertEqual(len(list(qa.plan("limits", 4))), 10)
        self.assertEqual(len(list(qa.plan("menu", 4, native=True))), 4)
        legacy = qa.arguments("Bench", "a", "b", limit=(144, 1))
        self.assertTrue(legacy[0].endswith(".uproject"))
        self.assertIn('-ExecCmds="t.MaxFPS 144,r.VSync 1,', qa.windows_args(legacy))
        native = qa.arguments("Bench", "Диск игры", "b", 0, (100, 0), native=True)
        self.assertEqual(native[0], "/Game/Street/Block")
        self.assertIn("-RayonSlot0", native)
        self.assertIn('-UserDir="Диск игры"', qa.windows_args(native))
        self.assertNotIn("t.MaxFPS 100", qa.windows_args(native))
        for cmd in (legacy, native):
            self.assertFalse(set(cmd) & {"-benchmark", "-NoSound", "-unattended", "-NoScreenMessages"})

    def test_packaged_paths_and_profile(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            pak = root / "Game/Rayon1992/Content/Paks/Rayon1992-Windows.pak"
            native = root / "Game/Rayon1992/Binaries/Win64/Rayon1992.exe"
            old = root / "Game/Engine/Binaries/Win64/UnrealGame.exe"
            for p in (pak, native, old):
                p.parent.mkdir(parents=True)
                p.touch()
            with self.assertRaises(ValueError):
                qa.packaged_files(root)
            old.unlink()
            self.assertEqual(qa.packaged_files(root), (native, pak, True))
            self.assertEqual(qa.packaged_files(root / "Game"), (native, pak, True))
            profile = qa.seed_limits(root, (30, 0))
            self.assertEqual(qa.read_limits(profile), (30, 0))
            with self.assertRaises(FileExistsError):
                qa.seed_limits(root, (144, 1))

    def test_menu(self):
        data = qa.log_data("LogTemp: Display: 17S.Menu.Ready\nLogExit: Exiting")
        qa.check_run(valid(data["events"]), "MenuProbe", None)
        with self.assertRaises(ValueError):
            qa.check_run(valid([qa.MENU, "Block.Ready"]), "MenuProbe", None)
        with self.assertRaises(ValueError):
            qa.check_run(dict(valid([qa.MENU]), dialogs=["modal"]), "MenuProbe", None)

    def test_restored_slot(self):
        events = ["Block.Ready", "Slot14.Restored.0", qa.READY, "Test.Complete"]
        qa.check_run(valid(events), "Bench", 0)
        with self.assertRaises(ValueError):
            qa.check_run(valid(events), "Bench", 1)
        with self.assertRaises(ValueError):
            qa.check_run(valid([events[0], qa.READY, events[1], events[-1]]), "Bench", 0)

    def test_reopened_map(self):
        events = ["Block.Ready", qa.READY, "Nav.Open", "Way.Set", "Nav.TimeFrozen", "Nav.Resume",
                  "Nav.Open", "Way.Clear", "Nav.TimeFrozen", "Nav.Resume", "Test.Way"]
        qa.check_run(valid(events), "Way", None)
        for bad in (events + ["Nav.PauseDrift"], events[:-1], events[:6] + events[7:]):
            with self.assertRaises(ValueError):
                qa.check_run(valid(bad), "Way", None)

    def test_comparison(self):
        def report(first, second, third):
            return {"version": 1, "protocol": {"first": "first_cache_unknown"}, "pak_sha256": "p",
                    "runs": {f"timing-{i}": {"visible_s": n, "ok": True}
                             for i, n in enumerate((first, second, third), 1)}}
        a, b = report(10, 8, 6), report(7, 5, 5)
        self.assertEqual(qa.compare(a, b)["repeat_median"]["delta"], -2)
        b["protocol"]["first"] = "cold_operator_attested"
        with self.assertRaises(ValueError):
            qa.compare(a, b)

    def test_audio_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            project = Path(d)
            (project / "SourceArt").mkdir()
            (project / "Content/Sound").mkdir(parents=True)
            for name in ("YardDriver17", "Block16"):
                (project / "SourceArt" / (name + ".dsl")).write_text(
                    '(\x60GameplayStatics.SpawnSound2D\x60 "/Game/Sound/Radio135.Radio135")')
            radio = project / "Content" / audio.RADIO
            radio.write_bytes(b"version https://git-lfs.github.com/spec/v1" + b"\n" * 180)
            data = audio.check(project, [], False)
            self.assertEqual(data["missing_or_invalid_uasset"], [audio.RADIO])
            radio.write_bytes(b"\xc1\x83\x2a\x9e" + bytes(200))
            data = audio.check(project, ["../../../Rayon1992/Content/Sound/Radio135.uasset"])
            self.assertEqual(data["missing_in_pak"], sorted({audio.MENU} | audio.MIXER))
            self.assertEqual(data["missing_or_invalid_uasset"], sorted({audio.MENU} | audio.MIXER))

    def test_screenshot_binding(self):
        line = "LogRayonUI: Display: 17S.Capture.Page.7.Goal.1"
        capture17.page_check(line, "Map", True)
        for malformed in (line + "\n" + line, line[:-1], "", line.replace(".7.", ".4.")):
            with self.assertRaises(ValueError):
                capture17.page_check(malformed, "Map", True)

    def test_focus_guard(self):
        from unittest.mock import Mock
        cap = capture17.Capture.__new__(capture17.Capture)
        cap.process = Mock(pid=13)
        cap.process.poll.return_value = None
        cap.ui = Mock()
        cap.ui.GetForegroundWindow.return_value = 31
        cap.window = 55
        with self.assertRaises(RuntimeError):
            cap.post(0x100, 120, 0)
        cap.ui.PostMessageW.assert_not_called()
        cap.ui.SetCursorPos.assert_not_called()

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "optional video decoder")
    def test_lossless_frame_container(self):
        # Synthetic colour bars, discarded on exit. No screenshots of the desktop.
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                            "testsrc=size=1600x900:rate=5", "-frames:v", "5", "-threads", "1",
                            str(folder / "%d.png")], check=True)
            result = folder / "test.mov"
            times = [0, .111, .345, .540, .91]
            samples = [(t, folder / f"{n}.png") for n, t in enumerate(times, 1)]
            capture17.make_movie(samples, result)
            probe = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                             "packet=pts_time", "-of", "json", str(result)])
            self.assertEqual([float(p["pts_time"]) for p in json.loads(probe)["packets"]], times)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-xerror", "-i", str(result),
                            "-f", "null", "-"], check=True)
            with self.assertRaises(ValueError):
                capture17.make_movie(list(reversed(samples)), folder / "bad.mov")

    def test_watchdog_marker(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "runtime.log"
            log.write_text("LogBlueprintUserMessages: [BP_BlockHUD_C_0] World15.Visible\n")
            with patch.object(qa.subprocess, "Popen") as popen:
                child = popen.return_value.__enter__.return_value
                child.returncode = 0
                child.poll.return_value = 0
                elapsed, code = qa.run_game(Path(d) / "test.exe", ["-ForceLogFlush"], log, 1, [])
                self.assertIsNotNone(elapsed)
                self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
