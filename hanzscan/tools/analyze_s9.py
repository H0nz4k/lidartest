#!/usr/bin/env python3
"""Aggregate analysis of S9 raw UART recordings; no spatial coordinates exported.

Use: --capture NAME FILE SECONDS (repeat), optionally --json OUTPUT.
Seconds is the requested recording duration, not a sensor-clock measurement.
The validity flag checks protocol and no-return codes, not absolute range truth.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import statistics

from compare_lidars import parse, stats, u16

THRESHOLDS = (3000, 4000, 5000, 6000, 7000, 8000, 8500, 9000, 10000)
BANDS = (0, 1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 32768)


def quantile(values, q):
    """Linear interpolation between order statistics (inclusive endpoints)."""
    if not values:
        return None
    v = sorted(values)
    index = (len(v)-1)*q
    a = int(index)
    return v[a] + (v[min(a+1, len(v)-1)]-v[a])*(index-a)


def pct(n, denominator):
    return round(100*n/denominator, 3) if denominator else None


def complete_turns(frames):
    """Only rotations between two observed high-to-low wrap transitions."""
    turns, current = [], []
    previous, started = None, False
    for frame in frames:
        for point in frame.points:
            angle = point[0]
            if previous is not None and previous > 300 and angle < 60:
                if started:
                    turns.append(current)
                current = []
                started = True
            if started:
                current.append(point)
            previous = angle
    return turns


def return_threshold(valid, turns, threshold):
    """All valid samples; recurrence among complete revolutions only."""
    qualifying = [p for p in valid if p[1] >= threshold]
    count_per_turn = [sum(p[1] >= threshold for p in t) for t in turns]
    # Count distinct turns containing a return beyond threshold in a 2° bin.
    # Publish only the largest recurrence count, never the angle or coordinates.
    recurrence = Counter()
    for turn in turns:
        recurrence.update({int(p[0]//2) for p in turn if p[1] >= threshold})
    present = sum(c > 0 for c in count_per_turn)
    multiple = sum(c >= 3 for c in count_per_turn)
    return {
        "threshold_mm": threshold,
        "samples": len(qualifying),
        "pct_of_valid": pct(len(qualifying), len(valid)),
        "raw_quality_nonzero": sum(p[2] > 0 for p in qualifying),
        "turns_with_return": present,
        "turns_with_return_pct": pct(present, len(turns)),
        "turns_with_three_or_more": multiple,
        "max_turns_same_2deg_bin": max(recurrence.values(), default=0),
    }


def repeatability(turns):
    """Per-turn angular-bin medians, then MAD over repeated revolutions.

    A descriptive, orientation-dependent dispersion, not absolute accuracy:
    1° bins mix surfaces and sample bearings; motion and scene changes matter.
    """
    by_angle = defaultdict(list)
    for turn in turns:
        by_turn = defaultdict(list)
        for angle, distance, _ in turn:
            by_turn[int(angle)].append(distance)
        for index, distances in by_turn.items():
            by_angle[index].append(statistics.median(distances))
    minimum = max(1, math.ceil(len(turns)*0.8))
    groups = []
    for lo, hi in [(0, 2000), (2000, 5000), (5000, 8000), (8000, 32768)]:
        mads = []
        for values in by_angle.values():
            if len(values) < minimum:
                continue
            med = statistics.median(values)
            if lo <= med < hi:
                mads.append(statistics.median(abs(x-med) for x in values))
        groups.append({"lo_mm": lo, "hi_mm_exclusive": hi,
                       "stable_1deg_bins": len(mads),
                       "median_mad_mm": statistics.median(mads) if mads else None})
    return {
        "bins_with_any_return": len(by_angle),
        "bins_with_return_in_at_least_80_pct_of_turns":
            sum(len(v) >= minimum for v in by_angle.values()),
        "bands": groups,
    }


def summary(name, data, seconds):
    if seconds <= 0 or not math.isfinite(seconds):
        raise ValueError("seconds must be positive and finite")
    frames, offsets, rejected = parse(data, "s9")
    if len(frames) < 2:
        raise ValueError(f"{name}: insufficient checksum-valid S9 frames")
    points = [p for frame in frames for p in frame.points]
    valid = [p for p in points if p[1] is not None]
    distances = [p[1] for p in valid]
    turns = complete_turns(frames)
    valid_turns = [[p for p in turn if p[1] is not None] for turn in turns]
    counts = [len(t) for t in valid_turns]
    turn_maxima = [max((p[1] for p in t), default=0) for t in valid_turns]
    rotation_rpm = [f.rpm for f in frames]
    advances = [(b.start-a.start)%360 for a,b in zip(frames,frames[1:])]
    spacing = Counter(b-a for a,b in zip(offsets,offsets[1:]))
    raw_no_return = Counter()
    for pos in offsets:
        for i in range(8):
            d = u16(data, pos+8+i*3)
            if d == 0 or d & 0x8000:
                raw_no_return[f"0x{d:04x}"] += 1
    quarters = []
    for i in range(4):
        a,b = len(turns)*i//4,len(turns)*(i+1)//4
        quarter = [p for t in valid_turns[a:b] for p in t]
        qdist = [p[1] for p in quarter]
        qtotal = sum(map(len,turns[a:b]))
        quarters.append({
            "quarter": i+1, "complete_turns": b-a,
            "return_pct": pct(len(quarter),qtotal),
            "median_mm": quantile(qdist, .5), "max_mm": max(qdist,default=None),
            "samples_ge_8000_mm":sum(p[1]>=8000 for p in quarter),
        })
    # Keep only aggregates. Do not retain coordinates, angle labels, or raw frames.
    return {
        "name": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
        "requested_seconds": seconds, "rejected_header_candidates": rejected,
        "prefix_bytes": offsets[0], "trailing_bytes": len(data)-offsets[-1]-36,
        "frame_spacing_counts": dict(sorted(spacing.items())),
        "stats": stats(frames, seconds),
        "frame_rpm": {"min":min(rotation_rpm), "mean":statistics.mean(rotation_rpm),
                      "max":max(rotation_rpm), "population_sd":statistics.pstdev(rotation_rpm)},
        "frame_angular_advance_deg":{"min":min(advances),"median":statistics.median(advances),"max":max(advances)},
        "no_return_raw_codes": dict(raw_no_return),
        "valid_returns_per_second": len(valid)/seconds,
        "raw_quality_zero_pct_of_valid": pct(sum(p[2]==0 for p in valid),len(valid)),
        "distance_mm": {"min":min(distances,default=None), "p50":quantile(distances,.5),
                        "p90":quantile(distances,.9),"p95":quantile(distances,.95),
                        "p99":quantile(distances,.99),"max":max(distances,default=None)},
        "complete_rotations": len(turns),
        "samples_per_complete_turn": {
            "min":min(map(len,turns),default=None),
            "median":quantile(list(map(len,turns)),.5), "max":max(map(len,turns),default=None)},
        "returns_per_complete_turn": {"min":min(counts,default=None),
            "median":quantile(counts,.5),"max":max(counts,default=None)},
        "max_distance_per_complete_turn_mm": {"min":min(turn_maxima,default=None),
            "p10":quantile(turn_maxima,.1),"median":quantile(turn_maxima,.5),
            "p90":quantile(turn_maxima,.9),"max":max(turn_maxima,default=None)},
        "thresholds": [return_threshold(valid,valid_turns,th) for th in THRESHOLDS],
        "distance_histogram": [
            {"lo_mm":lo,"hi_mm_exclusive":hi,
             "returns":sum(lo<=distance<hi for distance in distances)}
            for lo,hi in zip(BANDS,BANDS[1:])],
        "repeatability": repeatability(valid_turns),
        "quarters_by_rotation_count": quarters,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", nargs=3, action="append", required=True,
                        metavar=("NAME", "FILE", "SECONDS"))
    parser.add_argument("--json", type=Path, help="Write aggregate JSON; no raw/spatial data")
    args = parser.parse_args()
    output = {"schema": 1, "units": "candidate mm; degrees; seconds; RPM",
              "capture": [summary(name,Path(path).read_bytes(),float(seconds))
                          for name,path,seconds in args.capture]}
    text = json.dumps(output,indent=2,ensure_ascii=False,allow_nan=False)+"\n"
    if args.json:
        args.json.parent.mkdir(parents=True,exist_ok=True)
        args.json.write_text(text,encoding="utf-8")
    else:
        print(text,end="")


if __name__ == "__main__":
    main()
