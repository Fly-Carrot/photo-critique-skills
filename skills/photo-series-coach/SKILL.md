---
name: photo-series-coach
description: >-
  Photography series sequencing, pre-shoot field strategy, and recurring-flaw
  coaching workflow. Use when the user asks to sequence a photo essay, zine,
  social carousel, or portfolio set; plan how to approach light and geometry
  before a shoot (including overcast/night/bad weather); or audit recurring
  strengths and weak habits across multiple critiques or shoots.
---

# Photo Series Sequencing & Field Coach

Turn individual images into coherent visual sequences and sharpen shooting instincts before pressing the shutter.

> **Language rule**: Respond in the user's language (e.g., Chinese when asked in Chinese) while keeping framework terms consistent.

## Three Operating Modes

Select the mode matching the user's request (combine when helpful):

### Mode 1: Series Sequencing & Editing
Use when ordering 3–40 photos for an essay, exhibition, portfolio, zine, or multi-slide post.

1. **Prune the weakest link first**: Remove any frame that lowers the set's structural floor or repeats the exact same role as a stronger frame.
2. **Map shot scale & rhythm**:
   - Alternate **Wide (context/scale)** → **Medium (relationship/action)** → **Close-up (texture/detail/breath)**.
   - Avoid stacking 3+ identical focal distances or identical orientations consecutively unless building a deliberate typological grid.
3. **Verify color & tonal cohesion**: Ensure temperature, contrast curve, and saturation stay inside one believable visual family (neutralize jarring outliers or pull them from the set).
4. **Build pairings & anchors**:
   - **Opener**: Establishes place, light mood, or central question with immediate legibility.
   - **Diptych / Triptych pairs**: Match echo lines, opposing colors, near/far scale shifts, or quiet-vs-busy pauses.
   - **Closer**: Leaves lingering resonance (smaller, quieter, slightly pulled back, or poetic detail) rather than an abrupt climax.
5. **Output**: Numbered sequence with role labels (`Opener`, `Anchor`, `Detail Pause`, `Bridge`, `Closer`), pairing notes, and explicit cuts with 1-line reasons.

### Mode 2: Pre-Shoot Field Strategy
Use when preparing for a location, subject, weather condition, or portrait/street session.

Consult [references/field-and-sequencing-guide.md](./references/field-and-sequencing-guide.md) and deliver a practical 5-step field brief:
1. **Light first**: Target directional windows (golden low sun where shadows reach 1.5–2× subject height; side light, high backlight, doorway bounce, filtered canopy light). Give a concrete bad-weather pivot (`overcast`, `rain`, `midday harsh`) instead of cancelling.
2. **Spatial planes & canvas**: Identify clean backdrops and count planes (2 planes beat 1 flat wall; 3+ planes create depth).
3. **Composition as a verb**: *Discover → Seek vantage (low/high/step back for frame) → Anchor & wait 10–60s → Adjust distance (step closer to subtract, step back to add context)*.
4. **Orientation & focal discipline**: Choose H vs. V by dominant line momentum; test both orientations and 3 scales (wide/medium/detail) on promising setups.
5. **3 concrete mini-assignments** tailored to the location so the user shoots intentionally instead of hunting random landmarks.

### Mode 3: Recurring Flaw Audit & Growth Drills
Use when the user asks *"what mistakes do I keep making?"* or wants a periodic review across multiple photos/critiques.

1. Aggregate positive and flaw tags from the reviewed set (or past critique notes / local case records). When working from structured critique JSON, use `../photo-critique/scripts/build_gallery.py --input critiques.json --md audit.md --lang en|zh` so all totals, percentages, averages, and top recurring tags are computed dynamically rather than hardcoded.
2. Identify the **Top 2 recurring bottlenecks** (e.g., `cramped_space` + `hard_edge_cut`) and the **Top 2 reliable strengths**.
3. Prescribe **2 targeted single-rule field drills** (e.g., "One-walk constraint: 20 frames with zero accidental edge cuts and full base support on every vertical subject") and recommend an annual look-back prune to measure taste growth.
