#!/usr/bin/env python3
"""Query the optional local private photography critique case index.

Expects an optional JSON index at ../assets/critique_cases_index.json
(gitignored, local-only). Exits cleanly with a notice if absent.
"""

import argparse
import json
import os
import sys
from collections import Counter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_INDEX = os.path.join(SCRIPT_DIR, "..", "assets", "critique_cases_index.json")

GOOD_TAG_MAP = {
    "visual_balance": "视觉舒适与均衡",
    "minimal_subtraction": "简洁减法",
    "space_depth": "空间与纵深感",
    "frame_foreground": "框架与前景",
    "lines_geometry": "线条与几何秩序",
    "light_texture": "光影与质感",
    "color_restraint": "色彩氛围与克制",
    "narrative": "叙事与故事感",
    "moment_emotion": "瞬间与情绪",
    "subject_environment": "人物与环境互动",
    "relaxed_posture": "人物形态与松弛",
    "fresh_perspective": "视角新颖",
    "lingering_restraint": "耐看有余地",
    "series_rhythm": "组图节奏",
}

BAD_TAG_MAP = {
    "greedy_clutter": "贪多杂乱",
    "clutter_blocks": "画面脏/干扰块",
    "overlap_tangent": "元素重叠/地平线切割",
    "hard_edge_cut": "边角硬切/缺乏支撑",
    "cramped_space": "空间局促/比例失衡",
    "dead_black_blown": "无意义死黑/过曝",
    "no_interest_point": "无有效兴趣点",
    "stiff_silhouette": "剪影僵硬/断臂",
    "forced_pose_tilt": "刻意摆拍/硬拍斜",
    "cliche_postcard": "老套路/打卡感",
    "color_cast_garish": "色彩偏色/过艳",
    "narrative_mismatch": "叙事错位/难懂",
    "flat_light": "缺光影平淡",
    "over_edited": "过度裁切/后期过重",
}

VERDICT_MAP = {
    "strong": "推荐/优秀",
    "promising": "有亮点但有瑕疵",
    "ordinary": "一般/老套",
    "reshoot": "不成立/需重拍",
    "split": "两位老师有分歧",
    "teaching": "教学案例",
}

AUTHOR_MAP = {
    "learner": "网友/学员投稿",
    "host": "老师自拍",
    "master": "大师/杂志作品",
    "demo": "教学示范",
}

SOURCE_MAP = {
    "paid": "付费课程与充电长片",
    "public": "公开合集与短切片",
}


def resolve(val, mapping):
    if not val:
        return None
    return mapping.get(val.strip().lower(), val.strip())


def load_photos(index_path):
    if not os.path.exists(index_path):
        print(
            json.dumps(
                {
                    "available": False,
                    "message": (
                        f"Optional local case index not found at {index_path}. "
                        "Proceed using references/rubric.md and references/dual-lens.md."
                    ),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        sys.exit(0)
    with open(index_path, encoding="utf-8") as f:
        data = json.load(f)
    photos = []
    if isinstance(data, dict) and "videos" in data:
        for v in data["videos"]:
            for p in v.get("photos", []):
                photos.append(p)
    elif isinstance(data, dict) and "photos" in data:
        photos = data["photos"]
    return data, photos


def format_item(p):
    return {
        "global_id": p.get("global_id"),
        "source_group": p.get("source_group"),
        "folder": p.get("video_folder"),
        "title": p.get("video_title"),
        "timestamps": p.get("timestamps"),
        "author_type": p.get("author_type"),
        "verdict": p.get("verdict"),
        "good_tags": p.get("good_tags", []),
        "bad_tags": p.get("bad_tags", []),
        "has_comparison": bool(p.get("comparison_file")),
        "has_divergence": bool(p.get("has_divergence")),
        "related_existing_global_id": p.get("related_existing_global_id"),
        "visual_description": (p.get("visual_description") or "")[:160],
        "why_good": (p.get("why_good") or "")[:160],
        "why_bad": (p.get("why_bad") or "")[:160],
        "improvement_advice": (p.get("improvement_advice") or "")[:160],
        "host_divergence": (p.get("host_divergence") or "")[:160],
    }


def main():
    parser = argparse.ArgumentParser(
        description="Search the optional local photography critique case index."
    )
    parser.add_argument("--index", default=DEFAULT_INDEX, help="Path to critique_cases_index.json")
    parser.add_argument("--good-tag", help="Filter by positive tag (EN key or ZH label)")
    parser.add_argument("--bad-tag", help="Filter by flaw tag (EN key or ZH label)")
    parser.add_argument("--verdict", help="Filter by verdict (strong/promising/ordinary/reshoot/split/teaching or ZH)")
    parser.add_argument("--author", help="Filter by author type (learner/host/master/demo or ZH)")
    parser.add_argument("--source", help="Filter by source group (paid/public or ZH)")
    parser.add_argument("--keyword", help="Substring search across title, description, advice, quote")
    parser.add_argument("--with-comparison", action="store_true", help="Only include cases with before/after comparison")
    parser.add_argument("--divergence-only", action="store_true", help="Only include dual-lens divergence cases")
    parser.add_argument("--limit", type=int, default=5, help="Max results to return (default: 5)")
    parser.add_argument("--stats", action="store_true", help="Print summary counts and tag keys")
    args = parser.parse_args()

    data, photos = load_photos(args.index)

    if args.stats:
        out = {
            "available": True,
            "total_photos": len(photos),
            "by_source_group": dict(Counter(p.get("source_group") for p in photos)),
            "by_author_type": dict(Counter(p.get("author_type") for p in photos)),
            "by_verdict": dict(Counter(p.get("verdict") for p in photos)),
            "with_comparison": sum(1 for p in photos if p.get("comparison_file")),
            "with_divergence": sum(1 for p in photos if p.get("has_divergence")),
            "good_tag_keys": list(GOOD_TAG_MAP.keys()),
            "bad_tag_keys": list(BAD_TAG_MAP.keys()),
            "verdict_keys": list(VERDICT_MAP.keys()),
            "author_keys": list(AUTHOR_MAP.keys()),
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return

    good_q = resolve(args.good_tag, GOOD_TAG_MAP)
    bad_q = resolve(args.bad_tag, BAD_TAG_MAP)
    verdict_q = resolve(args.verdict, VERDICT_MAP)
    author_q = resolve(args.author, AUTHOR_MAP)
    source_q = resolve(args.source, SOURCE_MAP)
    kw = (args.keyword or "").strip().lower()

    matches = []
    for p in photos:
        if source_q and p.get("source_group") != source_q:
            continue
        if author_q and p.get("author_type") != author_q:
            continue
        if verdict_q and p.get("verdict") != verdict_q:
            continue
        if good_q and good_q not in (p.get("good_tags") or []):
            continue
        if bad_q and bad_q not in (p.get("bad_tags") or []):
            continue
        if args.with_comparison and not p.get("comparison_file"):
            continue
        if args.divergence_only and not p.get("has_divergence"):
            continue
        if kw:
            hay = " ".join(
                str(p.get(k) or "")
                for k in (
                    "video_title",
                    "visual_description",
                    "why_good",
                    "why_bad",
                    "improvement_advice",
                    "host_divergence",
                    "clean_quote",
                )
            ).lower()
            if kw not in hay:
                continue
        matches.append(p)

    # Prefer comparison pairs and master/strong examples lightly by sorting? Keep deterministic order.
    limit = max(1, min(args.limit, 25))
    result = {
        "available": True,
        "matched_total": len(matches),
        "returned": min(len(matches), limit),
        "cases": [format_item(p) for p in matches[:limit]],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
