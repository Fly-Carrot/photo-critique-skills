---
name: photo-critique
description: >-
  Structured, evidence-grounded single-photo critique, crop diagnosis, and
  aesthetic evaluation workflow. Use when the user asks to critique, rate,
  diagnose composition/light/color flaws, decide whether a photo is worth
  editing, propose crops or object removal, or suggest a grading direction
  before handing off to Lightroom Classic (`lightroom-photo-workflow`).
---

# Photo Critique & Structural Diagnosis

Evaluate one or a small set of photographs using an objective, rubric-driven editorial lens instead of vague compliments.

> **Language rule**: Respond in the user's language (e.g., Chinese when asked in Chinese) while keeping internal rubric keys, scripts, and references consistent.

## Default Aesthetic Profile & Style Modes

- **Default (`documentary-order`)**: New Topographics geometric order, restrained documentary color, honest local light, and anti-cliché framing. Reject artificial HDR, heavy vignette gimmicks, oversaturated skies, and tourist-snapshot flatness.
- **Optional overrides** (use only when the user asks or the image clearly demands it):
  - `street-raw`: Higher tolerance for motion blur, grit, imperfect borders, and shadow weight when moment and tension carry the frame.
  - `portrait-natural`: Prioritize subject relaxation, natural line-breaking, eye/face readability, and authentic environment interplay.
  - `experimental`: Separate intentional formal rule-breaking (tilt, extreme negative space, occlusion, stark flash) from accidental mistakes.

## 5-Step Critique Workflow

1. **Inspect honestly first (with RAW exposure fairness & anti-swap hygiene)**
   - Visually inspect every image provided (or fetch a detail preview via `lightroom-mcp` if referencing a Lightroom catalog photo; keep Lightroom MCP calls strictly serial).
   - For batches of **>5 photos**, inspect **1 image per call** (do not pack 10+ images into one parallel turn, which risks silent neighbor-caption swaps) and run a `1-by-1` visual match check on final recommendations.
   - Recognize **highlight-preserving spot-metered RAWs** (`-0.7` to `-1.7 EV`): do not confuse recoverable shadow depth with truly unrecoverable dead black. If running base-exposure calibration before final critique, dampen Lightroom `Auto Tone` to ~`55–65%` strength with `Vibrance: 0` / `Saturation: 0` so strong chiaroscuro stays intact.
   - State what the photograph actually shows in one concise sentence (subject, focal relationship, lighting direction, dominant color palette, aspect ratio).
   - Flag preview limits openly: micro-focus accuracy, subtle motion blur, fine high-ISO noise, and print shadow separation require the user's 100% zoom check.

2. **Scan with the Empirical Rubric (Dual-Score, 6 verdicts, 14 strengths, 14 flaws)**
   - Consult [references/rubric.md](./references/rubric.md) when scoring or checking edge cases.
   - Score on the **`1.0–5.0` (0.5-step) editorial scale**, reporting **Dual Scores** whenever edits can meaningfully elevate the frame:
     - **`Current Score`**: honest quality of the frame as shown right now.
     - **`Potential Score`**: realistic ceiling *after* clean cropping, leveling, small distraction cleanup, and restrained natural grading (never inflate; only score `>=4.0` when underlying structure, timing, and separation support it).
   - Assign **exactly one** verdict tier:
     - `Strong / Keep` (`推荐/优秀`)
     - `Promising with Fixable Flaws` (`有亮点但有瑕疵`)
     - `Ordinary / Formulaic` (`一般/老套`)
     - `Not Working / Reshoot` (`不成立/需重拍`)
     - `Split Verdict` (`两位老师有分歧`) — use when structure and documentary presence disagree
     - `Teaching Case` (`教学案例`) — useful primarily to illustrate a specific technique or mistake
   - Prioritize checking the **top 5 high-frequency flaw modes** first:
     1. Cramped space or unbalanced proportions
     2. Clutter / distracting background blocks touching the subject
     3. Greediness (trying to include near + far unrelated elements)
     4. Hard edge cuts / missing base support on structures or bodies
     5. Element tangencies / horizon slicing heads or poles growing out of subjects
   - Select up to 4 positive tags and up to 4 flaw tags; distinguish accidental defects from intentional choices.

3. **Apply the Mandatory Dual-Lens Contrast**
   - Consult [references/dual-lens.md](./references/dual-lens.md).
   - Always briefly compare how two distinct editorial sensibilities judge the image when any tension exists:
     - **Clean Structure Lens**: edge purity, geometric discipline, spatial breathing room, distraction removal, balanced exposure.
     - **Documentary Presence Lens**: lived-in truth, immediacy, narrative weight, tolerance for messy context or moody silhouette if emotion lands.
   - Conclude with which lens fits the user's stated goal (defaulting to `documentary-order`: clean structural boundaries paired with restrained real-world presence).

4. **Optional Local Case Evidence Lookup**
   - When a concrete structural flaw or comparison is central to your critique, query the optional local private case index (if installed at `./assets/critique_cases_index.json`) via:
     ```bash
     python3 ./scripts/query_cases.py --bad-tag cramped_space --with-comparison --limit 3
     ```
   - See `python3 ./scripts/query_cases.py --help` for filters (`--good-tag`, `--bad-tag`, `--verdict`, `--author`, `--keyword`, `--with-comparison`, `--divergence-only`, `--source`, `--stats`).
   - If the index file is absent (e.g., fresh clone from GitHub without local private assets), proceed seamlessly using [references/rubric.md](./references/rubric.md) and [references/dual-lens.md](./references/dual-lens.md) without failing.

5. **Deliver Actionable Fixes & Editing Handoff**
   - Give concrete, ranked next actions before any color grading:
     1. **Worth editing?** Clear Yes / Conditional (after crop or cleanup) / Skip.
     2. **Crop & Geometry**: Specific aspect ratio (e.g., 4:5 vertical, 1:1, 3:2 tighten), exact edge to trim, leveling cue, or base support to preserve. Never recommend aggressive cropping that destroys spatial logic or resolution unnecessarily.
     3. **Distraction Cleanup (Photoshop / Remove tool)**: Name only the specific small distraction worth removing (edge lamp stub, pole stump, trash block); do not suggest rewriting the whole scene.
     4. **Tone-First Color Direction**: Base tonal balance (protect highlights, keep honest shadow density) → restrained color palette / hue separation → mood. Prefer **open, airy, natural readability** over overly darkened midtones or heavy corner vignetting unless the scene genuinely demands dramatic chiaroscuro. Hand off cleanly to `lightroom-photo-workflow` when the user wants Lightroom execution.
   - **Offline Gallery & Report Export**: For multi-photo sets saved as JSON, run `./scripts/build_gallery.py --input critiques.json --html gallery.html --md report.md --lang en|zh` to produce a standalone base64-embedded WebP/JPEG gallery (`0` `file://` links) and dynamically aggregated Markdown summary.
   - **Memory disclaimer**: Remind the user when relevant that editorial verdicts measure standalone visual strength for a stranger—personal documentary or memory value always overrides technical scoring.

## Output Template (Concise)

1. **Verdict, Scores & Style Mode**: Tier + `Current → Potential` (e.g., `3.5 → 4.0`) + 1-sentence core judgment.
2. **Strengths** (2–4 bullet points mapped to concrete visual evidence).
3. **Flaws / Risks** (ranked, concrete locations in the frame).
4. **Dual-Lens Read**: Clean Structure vs. Documentary Presence (2 short lines).
5. **Action Plan**: Crop/aspect → optional cleanup → tone-first color direction (plus optional local case `#ID` parallels if retrieved).
