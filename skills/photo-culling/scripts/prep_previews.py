#!/usr/bin/env python3
"""Prepare orientation-corrected, optionally gamma-lifted review previews from RAW/image folders.

Stdlib-only Python 3 wrapper around `exiftool` and `ffmpeg` for safe 1-by-1
anti-swap visual culling and RAW underexposure fairness.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

RAW_EXTS = {".arw", ".cr3", ".cr2", ".nef", ".raf", ".dng", ".orf", ".rw2", ".pef", ".srw"}
IMG_EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}
ALL_EXTS = RAW_EXTS | IMG_EXTS


def parse_exif_dt(value):
    if not value:
        return None
    s = str(value).strip()
    m = re.match(r"(\d{4}):(\d{2}):(\d{2})\s+(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?", s)
    if m:
        y, mo, d, hh, mm, ss, frac = m.groups()
        us = int((frac or "0").ljust(6, "0")[:6])
        return datetime(int(y), int(mo), int(d), int(hh), int(mm), int(ss), us)
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def load_exclusions(exclude_manifest, exclude_file):
    excluded = set()
    if exclude_manifest and os.path.exists(exclude_manifest):
        data = json.load(open(exclude_manifest, encoding="utf-8"))
        items = data.get("photos", data) if isinstance(data, dict) else data
        for item in items:
            if isinstance(item, dict) and item.get("filename"):
                excluded.add(str(item["filename"]).lower())
            elif isinstance(item, str):
                excluded.add(item.lower())
    if exclude_file and os.path.exists(exclude_file):
        with open(exclude_file, encoding="utf-8") as f:
            for line in f:
                name = line.strip()
                if name and not name.startswith("#"):
                    excluded.add(os.path.basename(name).lower())
    return excluded


def measure_mean_luma(ffmpeg_bin, img_path):
    proc = subprocess.run(
        [
            ffmpeg_bin,
            "-v",
            "error",
            "-i",
            img_path,
            "-vf",
            "scale=64:-1,format=gray",
            "-f",
            "rawvideo",
            "pipe:1",
        ],
        capture_output=True,
    )
    if proc.returncode != 0 or not proc.stdout:
        return 128.0
    return sum(proc.stdout) / len(proc.stdout)


def extract_preview_bytes(exiftool_bin, path):
    ext = os.path.splitext(path)[1].lower()
    if ext not in RAW_EXTS:
        with open(path, "rb") as f:
            return f.read(), "direct"
    for tag in ("-PreviewImage", "-JpgFromRaw", "-OtherImage"):
        proc = subprocess.run([exiftool_bin, "-b", tag, path], capture_output=True)
        if proc.returncode == 0 and len(proc.stdout) >= 4096:
            return proc.stdout, tag.lstrip("-")
    return b"", "none"


def build_vf(orientation, max_edge, gamma_lift=None):
    filters = []
    orient = str(orientation or "")
    if "Rotate 90 CW" in orient:
        filters.append("transpose=1")
    elif "Rotate 270 CW" in orient:
        filters.append("transpose=2")
    elif "Rotate 180" in orient:
        filters.extend(["transpose=1", "transpose=1"])
    filters.append(f"scale='min({max_edge},iw)':'min({max_edge},ih)':force_original_aspect_ratio=decrease")
    if gamma_lift is not None and gamma_lift > 1.0:
        filters.append(f"eq=gamma={gamma_lift:.3f}")
    return ",".join(filters)


def process_one(rec, out_dir, exiftool_bin, ffmpeg_bin, max_edge, gamma_threshold, gamma_lift, do_gamma, quality):
    raw_path = rec["path"]
    stem = os.path.splitext(rec["filename"])[0]
    safe_stem = f"{rec['folder_tag']}_{stem}" if rec.get("folder_tag") else stem
    out_jpg = os.path.join(out_dir, f"{safe_stem}.jpg")

    data, src_kind = extract_preview_bytes(exiftool_bin, raw_path)
    if not data:
        return {"ok": False, "filename": rec["filename"], "error": "no embedded preview found"}

    ext = os.path.splitext(raw_path)[1].lower()
    in_args = ["-i", raw_path] if src_kind == "direct" and ext not in RAW_EXTS else ["-f", "mjpeg", "-i", "pipe:0"]
    in_bytes = None if src_kind == "direct" and ext not in RAW_EXTS else data

    tmp_jpg = out_jpg + ".tmp.jpg"
    vf_base = build_vf(rec.get("orientation", ""), max_edge)
    proc = subprocess.run(
        [ffmpeg_bin, "-y", "-v", "error"] + in_args + ["-frames:v", "1", "-vf", vf_base, "-q:v", str(quality), tmp_jpg],
        input=in_bytes,
        capture_output=True,
    )
    if proc.returncode != 0 or not os.path.exists(tmp_jpg) or os.path.getsize(tmp_jpg) < 512:
        if os.path.exists(tmp_jpg):
            os.unlink(tmp_jpg)
        return {"ok": False, "filename": rec["filename"], "error": proc.stderr.decode("utf-8", "ignore")[:160]}

    luma = measure_mean_luma(ffmpeg_bin, tmp_jpg)
    lifted = False
    if do_gamma and luma < gamma_threshold and gamma_lift > 1.0:
        vf_lift = build_vf(rec.get("orientation", ""), max_edge, gamma_lift=gamma_lift)
        proc2 = subprocess.run(
            [ffmpeg_bin, "-y", "-v", "error"] + in_args + ["-frames:v", "1", "-vf", vf_lift, "-q:v", str(quality), out_jpg],
            input=in_bytes,
            capture_output=True,
        )
        if proc2.returncode == 0 and os.path.exists(out_jpg) and os.path.getsize(out_jpg) > 512:
            lifted = True
            os.unlink(tmp_jpg)
        else:
            os.replace(tmp_jpg, out_jpg)
    else:
        os.replace(tmp_jpg, out_jpg)

    rec["jpeg_path"] = os.path.abspath(out_jpg)
    rec["preview_source"] = src_kind
    rec["mean_luma_raw_prev"] = round(luma, 1)
    rec["gamma_lifted"] = lifted
    return {"ok": True, "filename": rec["filename"], "gamma_lifted": lifted, "luma": round(luma, 1)}


def assign_burst_groups(records, gap_sec):
    sorted_recs = sorted(records, key=lambda r: (r.get("dt_iso") or "9999", r["filename"]))
    group_id = 0
    prev_dt = None
    prev_dir = None
    counts = {}
    for r in sorted_recs:
        dt = parse_exif_dt(r.get("dt_iso", ""))
        cur_dir = r.get("date_folder", "")
        if prev_dt is None or dt is None or cur_dir != prev_dir or abs((dt - prev_dt).total_seconds()) > gap_sec:
            group_id += 1
        gid = f"G{group_id:03d}"
        r["burst_group_id"] = gid
        counts[gid] = counts.get(gid, 0) + 1
        prev_dt = dt
        prev_dir = cur_dir
    for r in sorted_recs:
        r["burst_group_size"] = counts[r["burst_group_id"]]
    return sorted_recs


def collect_files(inputs, recursive, excluded):
    found = []
    seen_names = {}
    for raw_in in inputs:
        abs_in = os.path.abspath(os.path.expanduser(raw_in))
        if not os.path.isdir(abs_in):
            print(f"Warning: skipping non-directory {abs_in}", file=sys.stderr)
            continue
        walker = os.walk(abs_in) if recursive else [(abs_in, [], os.listdir(abs_in))]
        for root, _, files in walker:
            folder_name = os.path.basename(root.rstrip(os.sep))
            for fn in sorted(files):
                if fn.startswith("._"):
                    continue
                if os.path.splitext(fn)[1].lower() not in ALL_EXTS:
                    continue
                if fn.lower() in excluded:
                    continue
                full = os.path.join(root, fn)
                dup = seen_names.get(fn.lower(), 0)
                seen_names[fn.lower()] = dup + 1
                found.append(
                    {
                        "filename": fn,
                        "date_folder": folder_name,
                        "folder_tag": f"{folder_name}_{dup}" if dup > 0 else "",
                        "path": full,
                    }
                )
    return found


def main():
    parser = argparse.ArgumentParser(
        description="Extract orientation-corrected, optionally gamma-lifted previews and burst-grouped manifest JSON from RAW/image directories."
    )
    parser.add_argument("--input", "-i", nargs="+", required=True, help="One or more input folders containing RAW/image files.")
    parser.add_argument("--out-dir", "-o", required=True, help="Directory where extracted JPEG previews will be written.")
    parser.add_argument("--manifest", "-m", default=None, help="Output manifest JSON path (default: <out-dir>/manifest.json).")
    parser.add_argument("--recursive", action="store_true", help="Scan input folders recursively.")
    parser.add_argument("--exclude-manifest", default=None, help="Optional manifest JSON of already-reviewed filenames to skip.")
    parser.add_argument("--exclude-file", default=None, help="Optional text file listing filenames (one per line) to skip.")
    parser.add_argument("--max-edge", type=int, default=1024, help="Max long edge in pixels (default: 1024).")
    parser.add_argument("--quality", type=int, default=4, help="ffmpeg MJPEG qscale 2..12 (lower is better, default: 4).")
    parser.add_argument("--gamma-threshold", type=float, default=72.0, help="Apply gamma lift when mean luma is below this value (default: 72.0).")
    parser.add_argument("--gamma-lift", type=float, default=1.32, help="Non-clipping gamma lift factor for dark previews (default: 1.32).")
    parser.add_argument("--no-gamma-lift", action="store_true", help="Disable automatic dark-preview gamma lift.")
    parser.add_argument("--burst-gap-sec", type=float, default=90.0, help="Timestamp gap in seconds for burst clustering (default: 90).")
    parser.add_argument("--workers", type=int, default=8, help="Parallel worker count (default: 8).")
    args = parser.parse_args()

    exiftool_bin = shutil.which("exiftool")
    ffmpeg_bin = shutil.which("ffmpeg")
    if not exiftool_bin:
        print("Error: `exiftool` is required on PATH. Install via `brew install exiftool` or your OS package manager.", file=sys.stderr)
        sys.exit(2)
    if not ffmpeg_bin:
        print("Error: `ffmpeg` is required on PATH. Install via `brew install ffmpeg` or your OS package manager.", file=sys.stderr)
        sys.exit(2)

    out_dir = os.path.abspath(os.path.expanduser(args.out_dir))
    os.makedirs(out_dir, exist_ok=True)
    manifest_path = os.path.abspath(os.path.expanduser(args.manifest)) if args.manifest else os.path.join(out_dir, "manifest.json")

    excluded = load_exclusions(args.exclude_manifest, args.exclude_file)
    records = collect_files(args.input, args.recursive, excluded)
    if not records:
        print(json.dumps({"count": 0, "manifest": manifest_path, "message": "No matching images found."}, ensure_ascii=False))
        return

    # Batch EXIF query in chunks to stay safe on huge folders
    ex_by_path = {}
    paths = [r["path"] for r in records]
    for idx in range(0, len(paths), 200):
        chunk = paths[idx : idx + 200]
        proc = subprocess.run(
            [exiftool_bin, "-j", "-Orientation", "-DateTimeOriginal", "-ExposureCompensation", "-FocalLengthIn35mmFormat"] + chunk,
            capture_output=True,
            text=True,
        )
        if proc.stdout.strip():
            for row in json.loads(proc.stdout):
                ex_by_path[row["SourceFile"]] = row

    for r in records:
        er = ex_by_path.get(r["path"], {})
        dt_str = str(er.get("DateTimeOriginal", "") or "")
        dt = parse_exif_dt(dt_str)
        r["orientation"] = str(er.get("Orientation", "") or "")
        r["dateTimeOriginal"] = dt_str
        r["dt_iso"] = dt.isoformat() if dt else ""
        r["exposure_comp"] = str(er.get("ExposureCompensation", "") or "")
        r["focal_35mm"] = str(er.get("FocalLengthIn35mmFormat", "") or "")

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        results = list(
            ex.map(
                lambda r: process_one(
                    r,
                    out_dir,
                    exiftool_bin,
                    ffmpeg_bin,
                    args.max_edge,
                    args.gamma_threshold,
                    args.gamma_lift,
                    not args.no_gamma_lift,
                    args.quality,
                ),
                records,
            )
        )

    ok_recs = [r for r, res in zip(records, results) if res["ok"]]
    fails = [res for res in results if not res["ok"]]
    ok_recs = assign_burst_groups(ok_recs, args.burst_gap_sec)

    by_folder = {}
    for r in ok_recs:
        by_folder[r["date_folder"]] = by_folder.get(r["date_folder"], 0) + 1

    payload = {
        "count": len(ok_recs),
        "failed_count": len(fails),
        "gamma_lifted_count": sum(1 for r in ok_recs if r.get("gamma_lifted")),
        "burst_groups_count": len({r["burst_group_id"] for r in ok_recs}),
        "by_folder": by_folder,
        "photos": ok_recs,
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(
        json.dumps(
            {
                "count": payload["count"],
                "failed_count": payload["failed_count"],
                "gamma_lifted_count": payload["gamma_lifted_count"],
                "burst_groups_count": payload["burst_groups_count"],
                "manifest": manifest_path,
                "failed_samples": fails[:5],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
