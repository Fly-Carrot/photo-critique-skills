#!/usr/bin/env python3
"""Build a standalone offline HTML gallery (embedded base64 WebP/JPEG thumbnails)
and a dynamically aggregated Markdown report from structured critique JSON.

Zero third-party Python dependencies. Supports `--lang en|zh` and `--demo`.
"""

import argparse
import base64
import json
import mimetypes
import os
import shutil
import struct
import subprocess
import zlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

I18N = {
    "en": {
        "title": "Photo Critique Gallery",
        "funnel": "Total",
        "avg": "Avg Score",
        "tier1": "Tier 1 Keep",
        "tier2": "Tier 2 Fixable",
        "drop": "Drop / Skip",
        "all": "All",
        "all_dates": "All Dates",
        "sort_score": "Sort: Score ↓",
        "sort_potential": "Sort: Potential ↓",
        "sort_name": "Sort: Filename ↑",
        "search": "Search filename, tags, notes...",
        "dual_lens": "Dual-Lens:",
        "action": "Action:",
        "burst": "Burst:",
        "edited": "Edited VC",
        "base_exp": "Base Exp",
        "orig": "Original",
        "cur": "Cur",
        "pot": "Pot",
        "md_title": "Photo Critique & Audit Summary",
        "md_overview": "Overview",
        "md_by_date": "Breakdown by Date / Folder",
        "md_col_date": "Date / Folder",
        "md_col_count": "Count",
        "md_col_avg": "Avg Score",
        "md_col_t1": "Tier 1",
        "md_tags_title": "Recurring Strengths & Flaws",
        "md_top_good": "Top Strengths",
        "md_top_bad": "Top Flaws",
        "md_table_title": "Full Critique Table",
        "md_footer": "Note: Preview inspection cannot replace human 100% zoom checks for micro-focus, shutter shake, or fine shadow noise before deleting RAW files.",
    },
    "zh": {
        "title": "摄影评审离线画廊",
        "funnel": "总计",
        "avg": "均分",
        "tier1": "Tier 1 精选",
        "tier2": "Tier 2 可救",
        "drop": "Drop 淘汰",
        "all": "全部",
        "all_dates": "全部日期",
        "sort_score": "排序：现分 ↓",
        "sort_potential": "排序：潜力分 ↓",
        "sort_name": "排序：文件名 ↑",
        "search": "搜索文件名、标签或评语...",
        "dual_lens": "双视角：",
        "action": "精修建议：",
        "burst": "连拍：",
        "edited": "已修VC",
        "base_exp": "基曝",
        "orig": "原片",
        "cur": "现",
        "pot": "潜",
        "md_title": "摄影评审与强弱项汇总报告",
        "md_overview": "总体统计",
        "md_by_date": "按日期/目录统计",
        "md_col_date": "日期 / 目录",
        "md_col_count": "张数",
        "md_col_avg": "均分",
        "md_col_t1": "Tier 1",
        "md_tags_title": "高频强弱项统计",
        "md_top_good": "高频优势（Top Strengths）",
        "md_top_bad": "高频短板（Top Flaws）",
        "md_table_title": "完整逐图评审表",
        "md_footer": "技术边界提醒：预览图评审无法替代在 Lightroom 中 100% 放大核对微跑焦、轻微手震与暗部高感噪点；永久删除任何 RAW 原片前请先复核。",
    },
}


def make_synthetic_png_uri(rgb_top, rgb_bottom, stripe_rgb, width=160, height=120):
    """Generate a valid embedded PNG data URI using only Python stdlib (for --demo)."""
    rows = []
    for y in range(height):
        t = y / max(1, height - 1)
        r = int(rgb_top[0] * (1 - t) + rgb_bottom[0] * t)
        g = int(rgb_top[1] * (1 - t) + rgb_bottom[1] * t)
        b = int(rgb_top[2] * (1 - t) + rgb_bottom[2] * t)
        row = bytearray([0])
        for x in range(width):
            if abs(x - int(width * 0.62)) <= 2 or (height * 0.56 <= y <= height * 0.60 and x > width * 0.35):
                row.extend(stripe_rgb)
            else:
                row.extend((r, g, b))
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(ctype, data):
        crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    return "data:image/png;base64," + base64.b64encode(png).decode("ascii")


def encode_thumb(path, edge, quality, ffmpeg_bin, cwebp_bin):
    if ffmpeg_bin and cwebp_bin:
        p1 = subprocess.run(
            [
                ffmpeg_bin,
                "-v",
                "error",
                "-i",
                path,
                "-frames:v",
                "1",
                "-vf",
                f"scale='min({edge},iw)':'min({edge},ih)':force_original_aspect_ratio=decrease",
                "-f",
                "image2pipe",
                "-vcodec",
                "png",
                "pipe:1",
            ],
            capture_output=True,
        )
        if p1.returncode == 0 and p1.stdout:
            p2 = subprocess.run(
                [cwebp_bin, "-quiet", "-q", str(quality), "-o", "-", "--", "-"],
                input=p1.stdout,
                capture_output=True,
            )
            if p2.returncode == 0 and p2.stdout:
                return "data:image/webp;base64," + base64.b64encode(p2.stdout).decode("ascii")

    # Fallback: embed raw image bytes directly (no external tools required)
    mime = mimetypes.guess_type(path)[0] or "image/jpeg"
    with open(path, "rb") as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode("ascii")


def classify_tier(photo):
    raw = str(photo.get("cull_tier", "") or "").lower()
    if any(k in raw for k in ("tier 1", "a档", "a tier", "priority", "keep")):
        return "T1"
    if any(k in raw for k in ("tier 2", "b档", "b tier", "conditional", "fixable", "可救", "备选")):
        return "T2"
    if any(k in raw for k in ("drop", "c档", "c tier", "skip", "淘汰", "暂不")):
        return "DROP"
    score = float(photo.get("potential_score") or photo.get("score") or 0)
    if score >= 4.0:
        return "T1"
    if score >= 3.0:
        return "T2"
    return "DROP"


def esc_md(text):
    return str(text or "").replace("|", " / ").replace("\n", " ").strip()


def demo_photos():
    return [
        {
            "filename": "IMG_0001.ARW",
            "date_folder": "2026-01-10",
            "score": 4.0,
            "potential_score": 4.5,
            "cull_tier": "Tier 1",
            "verdict": "Strong / Keep",
            "shot_scale": "Wide",
            "scene_tag": "Concrete Pier",
            "visual_summary": "Monolithic pier rising out of calm morning harbor water under clean overcast light.",
            "good_tags": ["lines_geometry", "color_restraint", "space_depth"],
            "bad_tags": [],
            "dual_lens_read": "Structure praises crisp vertical divisions; Documentary values honest weathered concrete.",
            "action_advice": "Trim 5% left edge; keep airy natural overcast palette.",
            "thumb": make_synthetic_png_uri((198, 210, 218), (64, 98, 122), (235, 236, 232)),
        },
        {
            "filename": "IMG_0002.ARW",
            "date_folder": "2026-01-10",
            "score": 3.0,
            "potential_score": 4.0,
            "cull_tier": "Tier 2",
            "verdict": "Promising with Fixable Flaws",
            "shot_scale": "Medium",
            "scene_tag": "Shaded Storefront",
            "visual_summary": "Diagonal morning sunbeam across a shaded storefront and painted lane lines (-1 EV raw).",
            "good_tags": ["light_texture", "narrative", "moment_emotion"],
            "bad_tags": ["hard_edge_cut", "dead_black_blown"],
            "dual_lens_read": "Structure flags clipped top-right sign; Documentary embraces dramatic light slash.",
            "action_advice": "Crop out top-right sign, lift shadows +35 gently without flattening contrast.",
            "is_base_exp_vc": True,
            "thumb": make_synthetic_png_uri((42, 46, 52), (176, 152, 118), (230, 198, 108)),
        },
        {
            "filename": "IMG_0003.ARW",
            "date_folder": "2026-01-11",
            "score": 2.5,
            "potential_score": 2.5,
            "cull_tier": "Drop",
            "verdict": "Ordinary / Formulaic",
            "shot_scale": "Medium",
            "scene_tag": "Sidewalk Bikes",
            "visual_summary": "Crowded row of parked bicycles overlapping dark foliage with no clear focal anchor.",
            "good_tags": ["color_restraint"],
            "bad_tags": ["greedy_clutter", "overlap_tangent", "flat_light"],
            "dual_lens_read": "Both lenses agree the overlapping contours lack breathing room and visual hierarchy.",
            "action_advice": "Skip editing; step closer next time to isolate one repeating geometry.",
            "thumb": make_synthetic_png_uri((122, 128, 126), (72, 82, 74), (160, 112, 108)),
        },
    ]


def build_html(items, stats, lang):
    t = I18N[lang]
    embedded = json.dumps({"stats": stats, "photos": items, "labels": t}, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{t['title']} ({stats['total']})</title>
<style>
  :root {{
    --bg: #111315; --card: #1a1d21; --border: #2a2f36; --text: #e8ecf1;
    --muted: #9aa4b2; --accent: #7ec8b8; --gold: #e7c26d; --dim: #5e6773;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Helvetica Neue", sans-serif; background: var(--bg); color: var(--text); }}
  header {{ position: sticky; top: 0; z-index: 20; background: rgba(17,19,21,0.95); backdrop-filter: blur(10px); border-bottom: 1px solid var(--border); padding: 14px 20px; }}
  h1 {{ margin: 0 0 6px; font-size: 18px; font-weight: 600; }}
  .sub {{ font-size: 12px; color: var(--muted); margin-bottom: 10px; }}
  .controls {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
  button, select, input {{ background: #22262c; color: var(--text); border: 1px solid var(--border); border-radius: 7px; padding: 6px 10px; font-size: 12px; cursor: pointer; }}
  button.active {{ background: var(--accent); color: #0f1417; border-color: var(--accent); font-weight: 600; }}
  input[type="search"] {{ min-width: 200px; cursor: text; }}
  main {{ padding: 18px 20px 60px; max-width: 1520px; margin: 0 auto; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 14px; }}
  .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; overflow: hidden; display: flex; flex-direction: column; }}
  .thumb-wrap {{ position: relative; background: #0c0d0f; aspect-ratio: 4/3; display: flex; align-items: center; justify-content: center; overflow: hidden; cursor: zoom-in; }}
  .thumb-wrap img {{ width: 100%; height: 100%; object-fit: contain; }}
  .badge-tl {{ position: absolute; top: 8px; left: 8px; font-size: 11px; font-weight: 600; padding: 3px 7px; border-radius: 5px; }}
  .badge-T1 {{ color: #0f1417; background: var(--gold); }}
  .badge-T2 {{ color: #0f1417; background: var(--accent); }}
  .badge-DROP {{ color: #cbd2da; background: rgba(55,61,70,0.92); }}
  .badge-tr {{ position: absolute; top: 8px; right: 8px; font-size: 11px; padding: 3px 7px; border-radius: 5px; background: rgba(0,0,0,0.75); color: #f1f5f9; font-weight: 600; }}
  .body {{ padding: 11px 12px 13px; display: flex; flex-direction: column; gap: 6px; font-size: 12px; line-height: 1.5; }}
  .title-row {{ display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }}
  .fn {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-weight: 600; font-size: 13px; color: #fff; }}
  .meta {{ color: var(--muted); font-size: 11px; }}
  .tags {{ display: flex; flex-wrap: wrap; gap: 4px; }}
  .tag {{ font-size: 10px; padding: 2px 6px; border-radius: 4px; background: #262b33; color: #cbd2da; }}
  .tag.good {{ background: #1f332c; color: #90d8bf; }}
  .tag.bad {{ background: #382527; color: #ebb1b5; }}
  .box {{ background: #14171a; border-left: 2px solid var(--border); padding: 6px 8px; border-radius: 0 4px 4px 0; color: #d3d9e2; }}
  .box.adv {{ border-left-color: var(--accent); }}
  .modal {{ position: fixed; inset: 0; background: rgba(0,0,0,0.9); z-index: 99; display: none; align-items: center; justify-content: center; padding: 24px; cursor: zoom-out; }}
  .modal img {{ max-width: 96vw; max-height: 92vh; border-radius: 6px; }}
</style>
</head>
<body>
<header>
  <h1>{t['title']} ({stats['total']})</h1>
  <div class="sub">
    {t['funnel']}: <b>{stats['total']}</b> · {t['avg']}: <b>{stats['avg_score']:.2f}</b> ·
    {t['tier1']}: <b>{stats['tier_counts']['T1']}</b> · {t['tier2']}: <b>{stats['tier_counts']['T2']}</b> · {t['drop']}: <b>{stats['tier_counts']['DROP']}</b>
  </div>
  <div class="controls">
    <button class="active" data-tier="ALL">{t['all']} ({stats['total']})</button>
    <button data-tier="T1">{t['tier1']} ({stats['tier_counts']['T1']})</button>
    <button data-tier="T2">{t['tier2']} ({stats['tier_counts']['T2']})</button>
    <button data-tier="DROP">{t['drop']} ({stats['tier_counts']['DROP']})</button>
    <select id="dateFilter"><option value="ALL">{t['all_dates']}</option></select>
    <select id="sortBy">
      <option value="score">{t['sort_score']}</option>
      <option value="potential">{t['sort_potential']}</option>
      <option value="name">{t['sort_name']}</option>
    </select>
    <input id="q" type="search" placeholder="{t['search']}" />
  </div>
</header>
<main><div id="grid" class="grid"></div></main>
<div id="modal" class="modal"><img id="mimg" alt="" /></div>
<script>
const DATA = {embedded};
const L = DATA.labels;
let tier = 'ALL';
const grid = document.getElementById('grid');
const modal = document.getElementById('modal');
const mimg = document.getElementById('mimg');
modal.onclick = () => modal.style.display = 'none';

const dateSel = document.getElementById('dateFilter');
[...new Set(DATA.photos.map(p => p.date_folder).filter(Boolean))].sort().forEach(d => {{
  const opt = document.createElement('option');
  opt.value = d; opt.textContent = d; dateSel.appendChild(opt);
}});

function render() {{
  const df = dateSel.value;
  const sb = document.getElementById('sortBy').value;
  const q = document.getElementById('q').value.trim().toLowerCase();
  let list = DATA.photos.filter(p => {{
    if (tier !== 'ALL' && p.tier_code !== tier) return false;
    if (df !== 'ALL' && p.date_folder !== df) return false;
    if (q) {{
      const hay = [p.filename, p.scene_tag, p.visual_summary, p.action_advice, p.dual_lens_read, ...(p.good_tags||[]), ...(p.bad_tags||[])].join(' ').toLowerCase();
      if (!hay.includes(q)) return false;
    }}
    return true;
  }});
  if (sb === 'potential') list.sort((a,b) => (b.potential_score ?? b.score) - (a.potential_score ?? a.score) || b.score - a.score);
  else if (sb === 'name') list.sort((a,b) => a.filename.localeCompare(b.filename));
  else list.sort((a,b) => b.score - a.score || (b.potential_score ?? b.score) - (a.potential_score ?? a.score));

  grid.innerHTML = list.map(p => {{
    const sLabel = p.potential_score != null && p.potential_score !== p.score
      ? `${{L.cur}} ${{p.score.toFixed(1)}} → ${{L.pot}} ${{p.potential_score.toFixed(1)}}`
      : `${{p.score.toFixed(1)}}`;
    const stateTag = p.is_edited_vc ? L.edited : (p.is_base_exp_vc ? L.base_exp : L.orig);
    const burst = p.burst_note ? `<div class="meta"><b>${{L.burst}}</b> ${{p.burst_note}}</div>` : '';
    const dual = p.dual_lens_read ? `<div class="box"><b>${{L.dual_lens}}</b> ${{p.dual_lens_read}}</div>` : '';
    const act = p.action_advice ? `<div class="box adv"><b>${{L.action}}</b> ${{p.action_advice}}</div>` : '';
    return `<article class="card">
      <div class="thumb-wrap" onclick="mimg.src=this.querySelector('img').src;modal.style.display='flex'">
        <img src="${{p.thumb}}" loading="lazy" alt="${{p.filename}}" />
        <span class="badge-tl badge-${{p.tier_code}}">${{p.tier_code}}${{p.scene_tag ? ' · ' + p.scene_tag : ''}}</span>
        <span class="badge-tr">${{sLabel}}</span>
      </div>
      <div class="body">
        <div class="title-row">
          <span class="fn">${{p.filename}}</span>
          <span class="meta">${{p.date_folder || ''}} · ${{stateTag}}${{p.shot_scale ? ' · ' + p.shot_scale : ''}}</span>
        </div>
        <div class="tags">${{(p.good_tags||[]).slice(0,4).map(x=>`<span class="tag good">${{x}}</span>`).join('')}}${{(p.bad_tags||[]).slice(0,4).map(x=>`<span class="tag bad">${{x}}</span>`).join('')}}</div>
        <div>${{p.visual_summary || ''}}</div>
        ${{burst}}${{dual}}${{act}}
      </div>
    </article>`;
  }}).join('');
}}

document.querySelectorAll('header button[data-tier]').forEach(btn => {{
  btn.onclick = () => {{
    document.querySelectorAll('header button[data-tier]').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    tier = btn.dataset.tier;
    render();
  }};
}});
dateSel.onchange = render;
document.getElementById('sortBy').onchange = render;
document.getElementById('q').oninput = render;
render();
</script>
</body>
</html>"""


def build_markdown(items, stats, lang):
    t = I18N[lang]
    lines = [
        f"# {t['md_title']}",
        "",
        f"## {t['md_overview']}",
        "",
        f"- **{t['funnel']}**: `{stats['total']}` | **{t['avg']}**: `{stats['avg_score']:.2f} / 5.0`",
        f"- **{t['tier1']}**: `{stats['tier_counts']['T1']}` ({stats['tier_counts']['T1']/max(1,stats['total'])*100:.1f}%) | "
        f"**{t['tier2']}**: `{stats['tier_counts']['T2']}` ({stats['tier_counts']['T2']/max(1,stats['total'])*100:.1f}%) | "
        f"**{t['drop']}**: `{stats['tier_counts']['DROP']}` ({stats['tier_counts']['DROP']/max(1,stats['total'])*100:.1f}%)",
        "",
    ]

    if stats["by_date"]:
        lines += [
            f"## {t['md_by_date']}",
            "",
            f"| {t['md_col_date']} | {t['md_col_count']} | {t['md_col_avg']} | {t['md_col_t1']} |",
            "| :--- | :---: | :---: | :---: |",
        ]
        for df, info in sorted(stats["by_date"].items()):
            lines.append(f"| `{df}` | {info['count']} | `{info['avg']:.2f}` | **{info['t1']}** |")
        lines.append("")

    lines += [f"## {t['md_tags_title']}", "", f"### {t['md_top_good']}"]
    if stats["good_tags"]:
        for tag, cnt in stats["good_tags"][:8]:
            lines.append(f"- `{tag}`: **{cnt}** ({cnt/max(1,stats['total'])*100:.1f}%)")
    else:
        lines.append("- —")

    lines += ["", f"### {t['md_top_bad']}"]
    if stats["bad_tags"]:
        for tag, cnt in stats["bad_tags"][:8]:
            lines.append(f"- `{tag}`: **{cnt}** ({cnt/max(1,stats['total'])*100:.1f}%)")
    else:
        lines.append("- —")

    lines += [
        "",
        f"## {t['md_table_title']}",
        "",
        "| File | Tier | Score | Verdict | Summary | Action |",
        "| :--- | :---: | :---: | :--- | :--- | :--- |",
    ]
    order_rank = {"T1": 0, "T2": 1, "DROP": 2}
    for p in sorted(items, key=lambda x: (order_rank.get(x["tier_code"], 9), -x["score"], x["filename"])):
        sc = f"{p['score']:.1f} → {p['potential_score']:.1f}" if p.get("potential_score") is not None and p["potential_score"] != p["score"] else f"{p['score']:.1f}"
        lines.append(
            f"| `{p['filename']}` | `{p['tier_code']}` | `{sc}` | {esc_md(p.get('verdict', ''))} | {esc_md(p.get('visual_summary', ''))} | {esc_md(p.get('action_advice', ''))} |"
        )

    lines += ["", f"> {t['md_footer']}"]
    return "\n".join(lines) + "\n"


def compute_stats(items):
    tier_counts = Counter(p["tier_code"] for p in items)
    for k in ("T1", "T2", "DROP"):
        tier_counts.setdefault(k, 0)
    avg = sum(p["score"] for p in items) / len(items) if items else 0.0
    by_date = {}
    for df in sorted({p.get("date_folder", "") for p in items if p.get("date_folder")}):
        sub = [p for p in items if p.get("date_folder") == df]
        by_date[df] = {
            "count": len(sub),
            "avg": sum(p["score"] for p in sub) / len(sub),
            "t1": sum(1 for p in sub if p["tier_code"] == "T1"),
        }
    good = Counter(t for p in items for t in (p.get("good_tags") or []))
    bad = Counter(t for p in items for t in (p.get("bad_tags") or []))
    return {
        "total": len(items),
        "avg_score": avg,
        "tier_counts": dict(tier_counts),
        "by_date": by_date,
        "good_tags": good.most_common(),
        "bad_tags": bad.most_common(),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Generate a standalone offline HTML gallery (embedded base64 thumbnails) and dynamic Markdown report from critique JSON."
    )
    parser.add_argument("--input", "-i", default=None, help="Input critique JSON file ({'photos': [...]} or bare list).")
    parser.add_argument("--html", default=None, help="Output offline HTML gallery path.")
    parser.add_argument("--md", default=None, help="Optional output Markdown report path.")
    parser.add_argument("--lang", choices=("en", "zh"), default="en", help="UI and report language (default: en).")
    parser.add_argument("--thumb-edge", type=int, default=480, help="Thumbnail long edge in px when WebP-encoding (default: 480).")
    parser.add_argument("--thumb-quality", type=int, default=70, help="WebP quality 0..100 (default: 70).")
    parser.add_argument("--workers", type=int, default=8, help="Parallel thumbnail encoding workers (default: 8).")
    parser.add_argument("--demo", action="store_true", help="Use built-in synthetic sample photos (no local images required).")
    args = parser.parse_args()

    if not args.demo and not args.input:
        parser.error("Provide --input <critiques.json> or use --demo.")
    if not args.html and not args.md:
        parser.error("Provide at least one output path: --html and/or --md.")

    if args.demo:
        raw_photos = demo_photos()
    else:
        data = json.load(open(os.path.expanduser(args.input), encoding="utf-8"))
        raw_photos = data.get("photos", data) if isinstance(data, dict) else data

    ffmpeg_bin = shutil.which("ffmpeg")
    cwebp_bin = shutil.which("cwebp")

    def normalize(p):
        thumb = p.get("thumb", "")
        if not thumb and p.get("jpeg_path") and os.path.exists(p["jpeg_path"]):
            thumb = encode_thumb(p["jpeg_path"], args.thumb_edge, args.thumb_quality, ffmpeg_bin, cwebp_bin)
        return {
            "filename": str(p.get("filename", "")),
            "date_folder": str(p.get("date_folder", "")),
            "score": float(p.get("score") or 0.0),
            "potential_score": float(p["potential_score"]) if p.get("potential_score") is not None else None,
            "tier_code": classify_tier(p),
            "verdict": str(p.get("verdict", "")),
            "shot_scale": str(p.get("shot_scale", "")),
            "scene_tag": str(p.get("scene_tag", "")),
            "burst_note": str(p.get("burst_note", "")),
            "is_edited_vc": bool(p.get("is_edited_vc", False)),
            "is_base_exp_vc": bool(p.get("is_base_exp_vc", False)),
            "good_tags": list(p.get("good_tags") or []),
            "bad_tags": list(p.get("bad_tags") or []),
            "visual_summary": str(p.get("visual_summary", "")),
            "dual_lens_read": str(p.get("dual_lens_read", "")),
            "action_advice": str(p.get("action_advice", "")),
            "thumb": thumb,
        }

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        items = list(ex.map(normalize, raw_photos))

    stats = compute_stats(items)
    out_info = {"total": stats["total"], "lang": args.lang, "tier_counts": stats["tier_counts"]}

    if args.html:
        html_path = os.path.abspath(os.path.expanduser(args.html))
        os.makedirs(os.path.dirname(html_path), exist_ok=True)
        html_doc = build_html(items, stats, args.lang)
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_doc)
        out_info["html"] = html_path
        out_info["embedded_data_uris"] = html_doc.count("data:image/")
        out_info["file_uri_count"] = html_doc.count("file://")

    if args.md:
        md_path = os.path.abspath(os.path.expanduser(args.md))
        os.makedirs(os.path.dirname(md_path), exist_ok=True)
        md_doc = build_markdown(items, stats, args.lang)
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_doc)
        out_info["md"] = md_path

    print(json.dumps(out_info, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
