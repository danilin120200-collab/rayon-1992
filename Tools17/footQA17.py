"""Audit Motion17.Feet pairs. Pure stdlib, read-only, writes JSON to stdout.

    python -B work/footQA17.py work/run17_*.log
    python -B work/footQA17.py path/to/run.log --details --band 0.5 0.75

The two vectors after each marker are world-space foot_l and foot_r sockets
in cm. The logger is gated by HeroValid17, Photo, a speed threshold and a short time window.
An observation is not necessarily a game frame. No conversion to cm/s.
"""
import argparse
from collections import Counter
from dataclasses import dataclass
import glob
import json
import math
from pathlib import Path
import re
from statistics import median
import sys

NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
VECTOR = re.compile(r"\s*[, ]*".join(axis + r"\s*=\s*(" + NUMBER + ")" for axis in "XYZ"))
MESSAGE = re.compile(r"LogBlueprintUserMessages:\s*(?:(?:Display|Log|Warning):\s*)?"
                     r"(?:\[([^\]]+)\]\s*)?(.*)$")
FRAME = re.compile(r"\[\s*(\d{1,3})\s*\]\s*$")
SIDES = ("L", "R")


@dataclass(frozen=True)
class Sample:
    line: int
    owner: str
    state: str
    frame: object
    feet: tuple


def parse(lines, jump):
    """Keep messages from the marker owner together. Never repair half pairs."""
    counts = Counter(markers=0, complete=0, incomplete=0)
    cuts = Counter()
    segments, states, pending = [], {}, None
    broken = True
    for line_no, line in enumerate(lines, 1):
        found = MESSAGE.search(line.rstrip())
        if not found:
            continue
        owner, text = found.groups()
        owner, text = owner or "", text.strip()
        frame_match = FRAME.search(line[:found.start()])
        frame = int(frame_match[1]) if frame_match else None
        marker = text == "Motion17.Feet"
        if pending and (marker or owner == pending[1]):
            m = VECTOR.fullmatch(text)
            vec = tuple(map(float, m.groups())) if m else ()
            if vec and all(map(math.isfinite, vec)) and frame == pending[2]:
                pending[3].append(vec)
                if len(pending[3]) == 1:
                    continue
                sample = Sample(pending[0], owner, states.get(owner, "unknown"),
                                frame, tuple(pending[3]))
                pending = None
                counts["complete"] += 1
                if frame is not None:
                    counts["with_frame_index"] += 1
                if sample.feet[0] == sample.feet[1]:
                    counts["coincident_sockets"] += 1
                    broken = True
                    continue
                if not broken:
                    previous = segments[-1][-1]
                    reason = None
                    if previous.owner != owner or sample.state != previous.state:
                        reason = "owner_or_animation"
                    elif previous.frame is not None and frame is not None and (
                            frame - previous.frame) % 1000 != 1:
                        reason = "non_adjacent_frame_indices"
                    elif max(math.dist(a, b) for a, b in zip(previous.feet, sample.feet)) > jump:
                        reason = "large_3d_gap"
                    if reason:
                        cuts[reason] += 1
                        broken = True
                if broken:
                    segments.append([])
                segments[-1].append(sample)
                broken = False
                continue
            counts["incomplete"] += 1
            pending, broken = None, True
        if marker:
            pending = (line_no, owner, frame, [])
            counts["markers"] += 1
        elif text.startswith("Hero17.Anim."):
            states[owner] = text[len("Hero17.Anim."):]
            if segments and owner == segments[-1][-1].owner:
                broken = True
        elif text in ("Motion17.Initialized", "Hero17.Bound.Victor"):
            states.pop(owner, None)
            broken = True
    if pending:
        counts["incomplete"] += 1
    return segments, dict(counts), dict(cuts)


def summary(values):
    values = sorted(values)
    if not values:
        return None
    return {k: round(v, 4) for k, v in (
        ("median", median(values)), ("p95", values[math.ceil(.95 * len(values)) - 1]),
        ("max", values[-1]))}


def xy(a, b, side):
    return math.dist(a.feet[side][:2], b.feet[side][:2])


def windows(segment, band):
    """Select exclusively by Z, before examining any horizontal distance.

    Find maximal runs where one ankle is lower. Require an opposite lower
    ankle on both sides, so cuts and truncated runs are not presumed complete.
    Keep the contiguous samples around the lowest point of each such run.
    A tie is ambiguous. A one-sample minimum yields no measurable interval.
    """
    lower = []
    for sample in segment:
        left, right = (p[2] for p in sample.feet)
        lower.append(None if left == right else int(right < left))
    start = 0
    while start < len(segment):
        side, end = lower[start], start + 1
        while end < len(segment) and lower[end] == side:
            end += 1
        if (side is not None and start > 0 and end < len(segment)
                and lower[start - 1] == lower[end] == 1 - side):
            def z(i):
                return segment[i].feet[side][2]
            i = min(range(start, end), key=z)
            lo = hi = i
            ceiling = z(i) + band
            while lo > start and z(lo - 1) <= ceiling:
                lo -= 1
            while hi + 1 < end and z(hi + 1) <= ceiling:
                hi += 1
            if hi > lo:
                steps = [xy(segment[j], segment[j + 1], side) for j in range(lo, hi)]
                yield dict(side=SIDES[side], state=segment[i].state,
                           lines=[segment[lo].line, segment[hi].line],
                           min_z_cm=z(i), intervals=len(steps),
                           net_xy_cm=round(xy(segment[lo], segment[hi], side), 4),
                           path_xy_cm=round(sum(steps), 4),
                           peak_pair_xy_cm=round(max(steps), 4))
        start = end


def audit(lines, bands=(.5, .75), jump=90., details=False):
    segments, counts, cuts = parse(lines, jump)
    pairs = [(a, b) for seg in segments for a, b in zip(seg, seg[1:])]
    report = dict(counts=counts, segments=len(segments), excluded_gaps=cuts,
                  samples_by_state=dict(Counter(s.state for seg in segments for s in seg)),
                  adjacent_observations=len(pairs), all_pair_xy_cm={
                      label: summary(xy(a, b, side) for a, b in pairs)
                      for side, label in enumerate(SIDES)}, low_ankle_proxy=[])
    for band in bands:
        rows = [row for seg in segments for row in windows(seg, band)]
        result = dict(band_above_local_min_cm=band, windows=len(rows),
                      windows_by_side=dict(Counter(row["side"] for row in rows)),
                      windows_by_state=dict(Counter(row["state"] for row in rows)),
                      covered_intervals=sum(row["intervals"] for row in rows))
        for field in ("intervals", "net_xy_cm", "path_xy_cm", "peak_pair_xy_cm"):
            result[field] = summary(row[field] for row in rows)
        if details:
            result["details"] = rows
        report["low_ankle_proxy"].append(result)
    report["status"] = ("no_markers" if not counts["markers"] else
                        "no_adjacent_observations" if not pairs else
                        "no_complete_low_windows" if not any(r["windows"] for r in report["low_ankle_proxy"])
                        else "measured_ankle_motion_only")
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("logs", nargs="+", help="UE logs or wildcard paths")
    p.add_argument("--band", type=float, nargs="+", default=[.5, .75], help="Z tolerances in cm")
    p.add_argument("--jump", type=float, default=90., help="split when either ankle jumps this many cm in 3D")
    p.add_argument("--details", action="store_true", help="include each candidate window and source line range")
    args = p.parse_args()
    if not all(math.isfinite(n) and n > 0 for n in [*args.band, args.jump]):
        p.error("all distances must be finite and positive")
    paths = dict.fromkeys(Path(name) for pattern in args.logs for name in
                          ([pattern] if Path(pattern).is_file() else sorted(glob.glob(pattern)) or [pattern]))
    reports = []
    for path in paths:
        try:
            with path.open("rb") as f:
                encoding = "utf-16" if f.read(2) in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
            with path.open(encoding=encoding, errors="replace") as f:
                reports.append(dict(log=str(path), **audit(f, args.band, args.jump, args.details)))
        except OSError as error:
            reports.append(dict(log=str(path), status="unreadable", error=str(error)))
    output = {"units": "cm per observation pair or per low-ankle window",
              "scope": "HeroValid17, Photo, A: Pace16 > 120, now < 10. B: Pace16 > 14, now < 14. World-space ankle sockets only.",
              "limits": "Height-selected windows do not establish ground contact or sole slip. "
                        "Unlogged gaps may remain. This proxy uses no sample clock, speed or gait phase. Null means insufficient data.",
              "split_3d_cm": args.jump, "logs": reports}
    print(json.dumps(output, indent=2, allow_nan=False))
    return 2 if any(r["status"] == "unreadable" for r in reports) else 0


if __name__ == "__main__":
    sys.exit(main())
