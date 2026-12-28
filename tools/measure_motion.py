"""Estimate apparent background motion between video samples or timestamped stills."""

import argparse
import cmath
import csv
import math
import sys
from pathlib import Path
from statistics import median

import numpy as np

try:
    import cv2
except ImportError:
    cv2 = None


def samples(source, fps):
    """Use presentation timestamps when available and filename seconds for stills."""
    if source.is_dir():
        images = sorted(
            (float(p.stem), p)
            for p in source.iterdir()
            if p.suffix.lower() in {".png", ".jpg", ".jpeg"}
        )
        last = -1
        for t, path in images:
            if not math.isfinite(t) or t < 0 or t <= last:
                raise ValueError("Image times must be finite, unique and nonnegative")
            frame = cv2.imread(str(path))
            if frame is None:
                raise ValueError(f"Cannot decode {path.name}")
            yield t, frame
            last = t
        return

    if not source.is_file():
        raise ValueError(f"Missing source {source}")
    capture = cv2.VideoCapture(str(source))
    try:
        rate = capture.get(cv2.CAP_PROP_FPS)
        if not capture.isOpened() or not math.isfinite(rate) or rate <= 0:
            raise ValueError("Cannot read video or frame rate")
        next_time = 0
        previous = -1
        while capture.grab():
            t = capture.get(cv2.CAP_PROP_POS_MSEC) / 1000
            if not math.isfinite(t) or t <= previous or t < 0:
                t = previous + 1 / rate if previous >= 0 else 0
            previous = t
            if t + 1e-6 < next_time:
                continue
            ok, frame = capture.retrieve()
            if not ok:
                raise ValueError(f"Cannot decode frame at {t:g} s")
            yield t, frame
            if fps:
                next_time = (math.floor(t * fps + 1e-6) + 1) / fps
    finally:
        capture.release()


def background(shape, bands):
    h, w = shape
    mask = np.full((h, w), 255, np.uint8)
    # Avoid central action. A side or corner can still contain foreground.
    mask[int(0.2 * h) : int(0.8 * h), int(0.3 * w) : int(0.7 * w)] = 0
    for top, bottom in bands:
        mask[int(top * h) : math.ceil(bottom * h)] = 0
    return mask


def track(a, b, mask):
    """Keep corners seen outside the exclusions at both ends of a round trip."""
    distance = max(4, min(a.shape) / 55)
    points = cv2.goodFeaturesToTrack(a, 450, 0.008, distance, mask=mask)
    if points is None:
        return np.empty((0, 2)), np.empty((0, 2))
    options = {"winSize": (19, 19), "maxLevel": 3}
    dest, ok, error = cv2.calcOpticalFlowPyrLK(a, b, points, None, **options)
    back, rev, _ = cv2.calcOpticalFlowPyrLK(b, a, dest, None, **options)
    valid = (ok & rev).ravel().astype(bool)
    valid &= (error.ravel() < 25) & (
        np.linalg.norm(back - points, axis=2).ravel() < 1.5
    )
    src, dst = points[valid, 0], dest[valid, 0]
    x, y = dst.round().astype(int).T
    h, w = mask.shape
    inside = (x >= 0) & (x < w) & (y >= 0) & (y < h)
    keep = np.flatnonzero(inside)[mask[y[inside], x[inside]] > 0]
    return src[keep], dst[keep]


def measure(before, after, bands=((0.64, 0.84),)):
    """Fit a similarity in image coordinates. Blank motion fields mean no usable fit."""
    if before.shape != after.shape:
        raise ValueError("All frames must have the same dimensions")
    h, w = before.shape[:2]
    if max(h, w) > 720:
        size = (round(720 * w / max(h, w)), round(720 * h / max(h, w)))
        before, after = (
            cv2.resize(f, size, interpolation=cv2.INTER_AREA) for f in (before, after)
        )
        h, w = before.shape[:2]
    mask = background((h, w), bands)
    a, b = (cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in (before, after))
    src, dst = track(a, b, mask)
    change = sum(cv2.mean(cv2.absdiff(before, after), mask)[:3]) / 3
    fit = None
    support = np.empty((0, 2))
    if len(src) >= 3:
        fit, inliers = cv2.estimateAffinePartial2D(
            src,
            dst,
            method=cv2.RANSAC,
            ransacReprojThreshold=max(1.25, max(w, h) * 0.003),
        )
        if fit is not None:
            support = src[inliers.ravel().astype(bool)]
    count = len(support)
    ratio = count / max(1, len(src))
    row = {
        "state": "unresolved",
        "tracks": len(src),
        "inliers": count,
        "inlier_ratio": round(ratio, 3),
        "mean_change": round(change, 2),
        "scale": None,
        "dx_pct": None,
        "dy_pct": None,
        "cw_deg": None,
    }
    if (
        count < 12
        or ratio < 0.55
        or np.any(np.ptp(support, axis=0) < np.array([w, h]) * 0.25)
    ):
        if change >= 32 and count < 8:
            row["state"] = "possible_cut"
        return row
    center = np.array([w, h]) / 2
    dx, dy = (fit @ np.append(center, 1) - center) * 100 / [w, h]
    scale = math.hypot(fit[0, 0], fit[1, 0])
    angle = math.degrees(math.atan2(fit[1, 0], fit[0, 0]))
    row.update(
        state="measured",
        scale=round(scale, 6),
        dx_pct=round(float(dx), 4),
        dy_pct=round(float(dy), 4),
        cw_deg=round(angle, 4),
    )
    return row


def summary(rows, aspect):
    """Compose centered transforms in units of image height."""
    offset = 0j
    scale = 1
    angle = 0
    for row in rows:
        if row["state"] != "measured":
            raise ValueError(f"Cannot cross {row['state']} pair at {row['start_s']} s")
        motion = cmath.rect(row["scale"], math.radians(row["cw_deg"]))
        offset = motion * offset + complex(row["dx_pct"] * aspect, row["dy_pct"])
        scale *= row["scale"]
        angle += row["cw_deg"]
    return {
        "start_s": rows[0]["start_s"],
        "end_s": rows[-1]["end_s"],
        "pairs": len(rows),
        "median_inliers": median(r["inliers"] for r in rows),
        "median_inlier_ratio": round(median(r["inlier_ratio"] for r in rows), 3),
        "scale": round(scale, 6),
        "dx_pct": round(offset.real / aspect, 4),
        "dy_pct": round(offset.imag, 4),
        "cw_deg": round(angle, 4),
    }


def analyse(source, fps, bands, span):
    previous = None
    rows = []
    pairs = 0
    for t, frame in samples(source, fps):
        t = round(t, 6)
        if span and t < span[0]:
            continue
        if span and t > span[1]:
            break
        if previous is not None:
            start, before = previous
            row = {"start_s": start, "end_s": t, **measure(before, frame, bands)}
            pairs += 1
            if span:
                rows.append(row)
            else:
                yield row
        previous = t, frame
    if not pairs:
        raise ValueError("Need at least two samples")
    if span:
        h, w = previous[1].shape[:2]
        yield summary(rows, w / h)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source", type=Path, help="Video or folder of PNG/JPEG images named in seconds"
    )
    parser.add_argument(
        "--fps", type=float, help="Target video sample rate. Default uses all frames"
    )
    parser.add_argument("--span", type=float, nargs=2, metavar=("START", "END"),
                        help="Summarize one continuous interval in seconds")
    parser.add_argument(
        "--exclude",
        nargs=2,
        type=float,
        action="append",
        metavar=("TOP", "BOTTOM"),
        help="Exclude a row band from 0 to 1. Repeat for more. Default 0.64 0.84",
    )
    args = parser.parse_args(argv)
    if cv2 is None:
        parser.error("Install OpenCV with python -m pip install opencv-python-headless")
    if args.fps is not None and (not math.isfinite(args.fps) or args.fps <= 0):
        parser.error("Use a positive finite frame rate")
    if args.span and not 0 <= args.span[0] < args.span[1] < math.inf:
        parser.error("Use a finite interval with 0 <= START < END")
    bands = args.exclude or [(0.64, 0.84)]
    if not all(0 <= top < bottom <= 1 for top, bottom in bands):
        parser.error("Bands must satisfy 0 <= TOP < BOTTOM <= 1")
    try:
        writer = None
        for row in analyse(args.source, args.fps, bands, args.span):
            if writer is None:
                writer = csv.DictWriter(sys.stdout, fieldnames=list(row), lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
    except (OSError, ValueError, cv2.error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
