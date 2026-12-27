# Photo Critique Skills

A modular suite of three English-language agent skills for **structured photography critique**, **editorial culling**, and **series sequencing / field coaching**. Designed to sit upstream of a Lightroom Classic color-grading workflow so selection, cropping, and cleanup decisions happen *before* tone and color work.

## Skills Included

| Skill | Purpose | Typical Triggers |
| :--- | :--- | :--- |
| **`photo-critique`** | Single-photo critique, 6-tier verdict, empirical 14+14 strength/flaw scan, dual-lens contrast, crop & cleanup guidance, tone-first handoff. | *"Critique this frame"*, *"Is this worth editing?"*, *"How should I crop this?"* |
| **`photo-culling`** | Two-round editorial culling (burst grouping & tie-breakers → stranger-editor `Tier 1 / Tier 2 / Drop` selection) with non-destructive Lightroom guardrails. | *"Cull this shoot"*, *"Pick the best frame from this burst"*, *"Build a select set"* |
| **`photo-series-coach`** | Shot-scale sequencing & pairings, 5-step pre-shoot field strategy (including bad-weather pivots), and recurring-flaw audits with field drills. | *"Sequence these 12 photos"*, *"How should I shoot overcast architecture?"*, *"What mistakes do I keep making?"* |

## Aesthetic Profile & Style Modes

The default weighting (`documentary-order`) favors **New Topographics geometric order**, **restrained documentary color**, honest local light, and **anti-cliché framing** — while explicitly separating intentional formal rule-breaking from accidental mistakes.

Optional overrides can be requested per session:
- `documentary-order` *(default)*: Clean structural boundaries paired with restrained real-world presence.
- `street-raw`: Higher tolerance for grit, motion blur, imperfect edges, and shadow weight when timing carries the image.
- `portrait-natural`: Focus on relaxed posture, natural line-breaking, eye/face readability, and authentic environment interplay.
- `experimental`: Evaluates deliberate tilt, occlusion, stark flash, or extreme negative space on its own visual logic.

Every critique includes a brief **Dual-Lens Contrast** (*Clean Structure Lens* vs. *Documentary Presence Lens*) to keep evaluation honest instead of pretending a single score is absolute truth.

## Repository Structure

```text
photo-critique-skills/
├── .gitignore
├── CHANGELOG.md
├── LICENSE
├── README.md
├── examples/
│   └── sample-outputs.md           # Desensitized outputs for all 3 skills
└── skills/
    ├── photo-critique/
    │   ├── SKILL.md
    │   ├── assets/
    │   │   └── .gitignore          # Local private JSON datasets stay out of Git
    │   ├── references/
    │   │   ├── dual-lens.md
    │   │   └── rubric.md           # 1.0-5.0 scale, dual-score & 14+14 taxonomy
    │   └── scripts/
    │       ├── build_gallery.py    # Offline WebP/JPEG HTML gallery + dynamic MD (--lang en|zh)
    │       └── query_cases.py      # Stdlib-only CLI for an optional local case index
    ├── photo-culling/
    │   ├── SKILL.md                # 1-by-1 anti-swap culling protocol
    │   ├── references/
    │   │   └── culling-checklist.md
    │   └── scripts/
    │       └── prep_previews.py    # RAW preview extractor, EXIF rotator & gamma lift
    └── photo-series-coach/
        ├── SKILL.md
        └── references/
            └── field-and-sequencing-guide.md
```

## Quick Start (End-to-End Batch Workflow)

1. **Prepare clean, orientation-corrected previews** (optional dark-RAW gamma lift + burst grouping; requires `exiftool` and `ffmpeg` on `PATH`):
   ```bash
   python3 skills/photo-culling/scripts/prep_previews.py \
     --input /path/to/raw-folder \
     --out-dir ./review_previews \
     --burst-gap-sec 90
   ```
   *(Dark spot-metered previews with mean luma `<72` receive a non-clipping `gamma=1.32` lift and are flagged `gamma_lifted: true` so recoverable shadows are not misjudged as dead black.)*

2. **Run 1-by-1 anti-swap critique & culling**:
   - Evaluate **1 image per call** (never pack 10+ images into one parallel turn—prevents silent adjacent-image caption swaps).
   - Report **Dual Scores** (`Current → Potential`, `1.0–5.0` in `0.5` steps) alongside `Dual-Lens Read` and crop/cleanup/tone guidance.
   - Re-verify final shortlisted picks `1-by-1` (`0` mismatches).

3. **Generate a standalone offline HTML gallery + dynamic Markdown summary** (zero third-party Python dependencies; falls back cleanly to embedded JPEG if `ffmpeg`/`cwebp` are absent):
   ```bash
   # Try instantly with built-in synthetic demo frames (no photos required)
   python3 skills/photo-critique/scripts/build_gallery.py --demo --lang en --html demo_en.html --md demo_en.md
   python3 skills/photo-critique/scripts/build_gallery.py --demo --lang zh --html demo_zh.html --md demo_zh.md

   # Build from your own critique JSON
   python3 skills/photo-critique/scripts/build_gallery.py \
     --input critiques.json \
     --html gallery.html \
     --md report.md \
     --lang en
   ```

4. **Hand off winners to Lightroom Classic**: Crop/level first, calibrate tone naturally (dampen `Auto Tone` to ~`55–65%` with `Vibrance/Saturation: 0` if testing base exposure), and confirm micro-focus at 100% zoom before deleting any RAW originals.

See [examples/sample-outputs.md](examples/sample-outputs.md) for desensitized examples and [CHANGELOG.md](CHANGELOG.md) for `v1.1.0` highlights.

## Installation

### Antigravity / Shared Agent Skills Directory

Copy (or symlink) the three folders from `skills/` into your global skills root:

```bash
mkdir -p ~/.agents/skills ~/.gemini/config/skills
cp -R skills/photo-critique skills/photo-culling skills/photo-series-coach ~/.agents/skills/

# Symlink into Antigravity's global discovery directory
for s in photo-critique photo-culling photo-series-coach; do
  ln -sfn ~/.agents/skills/"$s" ~/.gemini/config/skills/"$s"
done
```

For workspace-scoped use, copy the three folders into `.agents/skills/` at the root of your repository.

### Claude Code / Codex

Place the same folders inside your agent's configured global or project `skills/` directory (standard `SKILL.md` YAML frontmatter format).

## Optional Local Case Index (`query_cases.py`)

`skills/photo-critique/scripts/query_cases.py` is a zero-dependency Python 3 CLI that queries an optional private local dataset placed at:

```text
skills/photo-critique/assets/critique_cases_index.json
```

If that file is absent (as in a fresh clone of this public repository), the script exits cleanly with status `0` and `"available": false`, and `photo-critique` continues seamlessly using `references/rubric.md` and `references/dual-lens.md`.

Example usage (when a local index is present):

```bash
python3 skills/photo-critique/scripts/query_cases.py --stats
python3 skills/photo-critique/scripts/query_cases.py --bad-tag cramped_space --with-comparison --limit 3
python3 skills/photo-critique/scripts/query_cases.py --divergence-only --limit 3
```

## Notes & Scope

- These skills evaluate standalone visual strength from a stranger-editor perspective; personal documentary or memory value always overrides rubric verdicts.
- AI preview inspection cannot replace human 100% zoom checks for critical focus, subtle motion blur, fine shadow noise, or print tone before deleting RAW files.
- No private photographs, transcripts, or third-party media datasets are distributed in this repository.

## License

[MITNC-1.1](LICENSE)
