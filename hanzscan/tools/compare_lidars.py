#!/usr/bin/env python3
"""Offline comparison of passive 115200 baud UART captures (ETA/360 S9).

No serial writes, motion or network access. Distance is a decoded candidate mm
value, not independently calibrated. Record each stationary scan for the same
duration/geometry; the supplied duration is wall-clock, not a sensor timestamp.
"""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass
from pathlib import Path
import statistics
import struct


def u16(data, offset):
    return struct.unpack_from("<H", data, offset)[0]


def eta_checksum(data):
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = ((crc << 1) ^ (0x4D if crc & 0x80 else 0)) & 0xFF
    return crc


def s9_checksum(data):
    """Empirical checksum: rolling little-endian word sum, uint32, fold to 15 bits."""
    if len(data) != 34:
        raise ValueError("S9 checksum needs the first 34 bytes")
    acc = 0
    for word in struct.unpack("<17H", data):
        acc = ((acc << 1) + word) & 0xFFFFFFFF
    return ((acc & 0x7FFF) + (acc >> 15)) & 0x7FFF


@dataclass(frozen=True)
class Frame:
    start: float
    end: float
    rpm: float
    points: tuple  # (angle degrees, distance mm or None, raw quality)


def decode_frame(data, model):
    if model == "eta":
        if len(data) != 47 or data[:2] != b"\x54\x2c" or eta_checksum(data[:-1]) != data[-1]:
            return None
        angle = lambda v: v / 100
        start, end = angle(u16(data, 4)), angle(u16(data, 42))
        rpm, count, offset, invalid = u16(data, 2) / 6, 12, 6, 0
    elif model == "s9":
        if len(data) != 36 or data[:4] != b"\x55\xaa\x03\x08" or s9_checksum(data[:-2]) != u16(data, 34):
            return None
        angle = lambda v: ((v & 0x7FFF) - 0x2000) / 64
        start, end = angle(u16(data, 6)), angle(u16(data, 32))
        # Consistent with observed wrap rate; not a calibrated tachometer.
        rpm, count, offset, invalid = u16(data, 4) / 64, 8, 8, 0x8000
    else:
        raise ValueError(f"Unknown model: {model}")
    if not (0 <= start < 360 and 0 <= end < 360):
        return None
    span = (end - start) % 360
    points = []
    for i in range(count):
        d = u16(data, offset + 3*i)
        points.append(((start + span*i/(count-1)) % 360,
                       d if d != invalid and 0 < d < 0x8000 else None,
                       data[offset + 3*i + 2]))
    return Frame(start, end, rpm, tuple(points))


def parse(data, model):
    header, size = (b"\x54\x2c", 47) if model == "eta" else (b"\x55\xaa\x03\x08", 36)
    frames, offsets, rejected = [], [], 0
    index = 0
    while True:
        index = data.find(header, index)
        if index < 0 or index + size > len(data):
            break
        frame = decode_frame(data[index:index+size], model)
        if frame is None:
            rejected += 1
            index += 1
        else:
            frames.append(frame)
            offsets.append(index)
            index += size
    return frames, offsets, rejected


def stats(frames, seconds):
    points = [p for f in frames for p in f.points]
    valid = [p[1] for p in points if p[1] is not None]
    turns = sum((b.start-a.start)%360 for a,b in zip(frames,frames[1:]))/360
    results = dict(frames=len(frames), points=len(points), valid=len(valid),
                   valid_pct=100*len(valid)/len(points), points_sec=len(points)/seconds,
                   observed_turns=turns, rpm_from_angles=turns*60/seconds,
                   rpm_field=statistics.mean(f.rpm for f in frames),
                   points_turn=len(points)/turns if turns else 0,
                   angular_step=statistics.median((f.end-f.start)%360/(len(f.points)-1) for f in frames),
                   max_mm=max(valid, default=0))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eta", type=Path, required=True)
    parser.add_argument("--s9", type=Path, required=True)
    parser.add_argument("--seconds", type=float, default=10)
    parser.add_argument("--csv-dir", type=Path, help="Optional decoded points, keep local")
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error("--seconds must be positive")
    for model, path in (("eta", args.eta), ("s9", args.s9)):
        data = path.read_bytes()
        frames, offsets, rejected = parse(data, model)
        if not frames:
            print(f"{model}: no validated frames ({rejected} rejected candidates)")
            return 1
        print(f"\n{model}: {len(data)} B, {rejected} rejected header candidates, "
              f"frame spacing {Counter(b-a for a,b in zip(offsets,offsets[1:])).most_common(3)}")
        for key, value in stats(frames, args.seconds).items():
            print(f"  {key}: {value:.3f}" if isinstance(value, float) else f"  {key}: {value}")
        if args.csv_dir:
            args.csv_dir.mkdir(parents=True, exist_ok=True)
            with (args.csv_dir/f"{model}.csv").open("w", newline="") as out:
                writer = csv.writer(out)
                writer.writerow(("frame", "angle_deg", "distance_mm", "quality_raw"))
                for i, frame in enumerate(frames):
                    writer.writerows((i, *p) for p in frame.points)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
