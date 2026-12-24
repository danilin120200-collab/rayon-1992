"""Audit packaged asset names against the actual audio calls in the two UE graphs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

CALL = re.compile(r'\x60GameplayStatics\.(?:Play|Spawn)Sound(?:2D|AtLocation|Attached)\x60\s*'
                  r'"/Game/([\w/-]+)\.([\w-]+)"')
MENU = "UI17S/Menu.uasset"
MIXER = {"UI17S/MX_Menu.uasset", *("UI17S/SC_" + bus + ".uasset"
                                  for bus in ("Music", "Radio", "Speech", "Fx", "Ambient"))}
RADIO = "Sound/Radio135.uasset"


def audio_calls(project):
    used = Counter()
    for graph in ("Block16", "YardDriver17"):
        dsl = (project / "SourceArt" / (graph + ".dsl")).read_text("utf-8-sig")
        calls = CALL.findall(dsl)
        if not calls:
            raise ValueError(f"No literal audio calls in {graph} graph")
        for package, object_name in calls:
            if package.startswith("/") or Path(package).name != object_name:
                raise ValueError("Check audio reference: " + package + "." + object_name)
            used[package + ".uasset"] += 1
    if RADIO not in used:
        raise ValueError("The car radio reference is absent")
    return used


def check(project, entries=None, native=True):
    counts = audio_calls(project)
    required = set(counts)
    if native:
        required.add(MENU)
        required.update(MIXER)
    missing = []
    for path in sorted(required):
        file = project / "Content" / path
        if not file.is_file() or file.stat().st_size < 128:
            missing.append(path)
            continue
        with file.open("rb") as f:
            if f.read(4) != b"\xc1\x83\x2a\x9e":  # PACKAGE_FILE_TAG, also excludes LFS pointers
                missing.append(path)
    result = {"calls": sum(counts.values()), "graph_references": dict(sorted(counts.items())),
              "required_menu_asset": MENU if native else None, "mixer": sorted(MIXER) if native else [],
              "missing_or_invalid_uasset": missing,
              "missing_in_pak": None}
    if entries is not None:
        names = {s.replace("\\", "/").lower().removeprefix("../../../").removeprefix("rayon1992/content/")
                 for s in entries}
        result["missing_in_pak"] = sorted(p for p in required if p.lower() not in names)
    return result


def pak_entries(tool, pak):
    data = subprocess.run([str(tool), str(pak), "-List"], capture_output=True, check=True).stdout
    listing = data.decode("utf8", errors="replace").replace("\\", "/")
    names = re.findall(r'"([^"]+?\.uasset)"', listing, re.I)
    if not names:
        raise ValueError("No packages found in the UnrealPak listing")
    return names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="directory with Rayon1992.uproject, Content and SourceArt")
    parser.add_argument("--legacy", action="store_true", help="17R WinForms launcher uses an external WAV")
    parser.add_argument("--unrealpak", type=Path)
    parser.add_argument("--pak", type=Path)
    args = parser.parse_args()
    if bool(args.unrealpak) != bool(args.pak):
        parser.error("Pass --unrealpak and --pak together")
    listing = pak_entries(args.unrealpak, args.pak) if args.pak else None
    data = check(args.project, listing, not args.legacy)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return int(bool(data["missing_or_invalid_uasset"] or data["missing_in_pak"]))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.SubprocessError) as err:
        sys.exit(str(err))
