---
name: photo-culling
description: >-
  Two-round editorial photo culling and burst-selection workflow for batches of
  photographs or Lightroom Classic folders/collections. Use when the user asks
  to cull a shoot, pick the best frame from a burst or repeated setup, filter
  out redundant shots, or build a Pick/select collection with an objective
  New Topographics and restrained documentary eye.
---

# Photo Culling & Burst Selection

Run a decisive, magazine-editor two-round cull across a batch of photographs instead of approving everything politely.

> **Language rule**: Respond in the user's language (e.g., Chinese when asked in Chinese) while keeping rubric terms consistent.

## Default Aesthetic Profile

- **Primary preference (`documentary-order`)**: New Topographics geometric order, calm structural balance, honest light, crisp edge separation, and restrained documentary color. Avoid rewarding postcard clichés or superficial over-processing.
- Honor any explicit style override (`street-raw`, `portrait-natural`, `experimental`) stated by the user.

## Safe Lightroom & Batching Guardrails (Anti-Swap Protocol)

1. **Strictly serial `lightroom-mcp` calls**: Issue only one Lightroom MCP call at a time and wait for its result.
2. **Non-destructive by default**: Never delete files from disk or call `remove_photos_from_catalog` without explicit user confirmation of the exact list. Only set Pick flags, ratings, color labels, or add to a Collection when the user asks to apply selections in Lightroom.
3. **1-Image-Per-Call Anti-Swap Protocol (CRITICAL for >5 photos)**:
   - **Never** send 10+ images in a single parallel vision turn for per-photo scoring or captioning. Vision models silently permute adjacent filename-to-image bindings under heavy parallel image loads — and 10-image parallel verification passes miss the same swaps.
   - Instead, run a **4-stage swap-proof pipeline**:
     1. **Round 1 fast 1-by-1 screening**: Inspect **exactly 1 JPEG per lightweight call** (parallel across independent calls is safe because each call sees only 1 image).
     2. **Programmatic burst clustering**: Group chronologically by EXIF timestamp gaps (`<=90–120s`, and cross-check against any previously selected set) via `./scripts/prep_previews.py`.
     3. **Round 2 deep 1-by-1 critique**: Inspect survivors **1 image per call** (use small 2–3 frame comparisons *only* when picking the tie-breaker inside a single tight burst).
     4. **Mandatory 1-by-1 verification gate**: Before delivering a shortlist or gallery, verify every recommended frame with a 1-image-per-call visual match check (`0` mismatches remaining).
4. **RAW Underexposure Protection**:
   - Spot-metered `-0.7` to `-1.7 EV` RAW previews often appear deceptively dark straight out of camera. Use `./scripts/prep_previews.py` (non-clipping `gamma=1.32` lift when mean luma `<72`) to avoid mistakenly rejecting recoverable compositions as dead black.
   - If calibrating base exposure in Lightroom before final critique, dampen `Auto Tone` to **55–65% intensity** with `Vibrance: 0` and `Saturation: 0` so dramatic chiaroscuro is not flattened into HDR.

## Two-Round Editorial Culling Workflow

1. **Round 1: Burst Grouping & Hard-Flaw Elimination**
   - Group photos shot from the same spot/setup or waiting for moving subjects (people, vehicles, birds, light breaks).
   - Consult [references/culling-checklist.md](./references/culling-checklist.md) for tie-breakers.
   - Within each burst, select **1 winner** (at most 2 if genuinely distinct moments or horizontal vs. vertical uses) using:
     1. Subject separation & clean silhouette (no overlapping tangents or pole-through-head)
     2. Moving-element placement inside the visual geometry
     3. Edge integrity & base support (no accidental half-cut bodies or corner snags)
     4. Posture relaxation, eye direction, or peak gesture
     5. Highlight/shadow usability
   - Give a crisp **1-line comparative rationale** per burst (e.g., why Winner beats Runner-up).
   - Move blurred, badly clipped, or strictly redundant frames to `Drop / Redundant`.

2. **Round 2: Stranger-Editor Selection**
   - Judge every Round 1 survivor as an editor **who was not on location**.
   - Ask: *"Without hearing the photographer's story, can a stranger immediately read the light, structure, tension, or atmosphere?"*
   - Classify survivors into three crisp tiers:
     - **`Tier 1 — Priority Pick`**: Standalone strong frame; clean edges, clear order or emotional beat, ready for restrained grading.
     - **`Tier 2 — Conditional / Crop-Dependent`**: Strong discovery or documentary value, but needs a specific crop, leveling, or tiny edge cleanup before grading (or works well as a sequence bridge).
     - **`Drop / Redundant`**: Technically usable yet flat, repetitive, cliché, or strictly outclassed by another frame from the same shoot.
   - **Scale check**: Aim for honest selectivity (typically 10–25% `Tier 1` on a dense shoot) unless the user specifically asks for a broader documentary archive.

3. **Optional Execution, Offline Gallery & Handoff**
   - To inspect a batch visually without broken links, generate a standalone offline HTML gallery + dynamic Markdown summary using `../photo-critique/scripts/build_gallery.py --lang en|zh`.
   - If the user asks to apply selections in Lightroom Classic, add `Tier 1` (and `Tier 2` only if requested) to the named Collection or set Pick flags serially.
   - Remind the user about micro-focus verification at 100% zoom before final deletion of any raw files.
   - For the top `Tier 1` / `Tier 2` picks that need editing decisions, hand off cleanly to `photo-critique` or `lightroom-photo-workflow`.

## Output Format (Concise Table + Summary)

- **Batch Summary**: Total reviewed → `Tier 1` count / `Tier 2` count / `Drop` count.
- **Selected Picks** (filename/ID, tier, 1-line reason, optional crop note).
- **Burst Winners** (grouped setups showing winner vs. dropped duplicates).
- **Optional Drops** (grouped briefly with shared reason: redundant, tangent, flat light, hard edge cut).
