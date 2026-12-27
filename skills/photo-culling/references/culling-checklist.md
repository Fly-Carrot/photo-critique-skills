# Editorial Culling Checklist

Use this quick checklist during Round 1 (burst tie-breakers) and Round 2 (stranger-editor selection).

## 1. Burst Tie-Breaker Order

When 2–10 photos share essentially the same frame and light:

1. **Separation**: Do moving figures, vehicles, or animals sit cleanly apart with no awkward overlap?
2. **Positional Timing**: Are subjects placed at balanced anchor points with breathing space in the direction they move or look?
3. **Edge Cleanliness**: Which frame avoids half-entering passersby, clipped lamp stubs, or amputated foreground limbs?
4. **Gesture / Expression**: Which frame captures the most natural stride, relaxed tilt, or quiet tension?
5. **Tonal Headroom**: Which frame holds clean highlights without muddy crushed faces?

Keep **1 frame per moment**. Only keep a second frame if orientation (`H` vs `V`), distance, or subject pairing creates a distinct editorial role.

## 2. New Topographics & Documentary-Order Alignment

Keep shots that reward repeat viewing:
- Clear pattern, repetition, or quiet spatial rhythm across everyday architecture, parking lots, signage, coastlines, markets, or urban seams.
- Straight verticals and intentional plane divisions (unless a deliberate angle drives motion).
- Ordinary human presence that adds scale, humor, or quiet narrative rather than theatrical posing.
- Restrained light and honest local color—prefer slightly imperfect authentic scenes over polished tourist clichés.

Watch out for false-positive keeps:
- *"I waited a long time here"* — effort does not improve a crowded tangent.
- *"The place looks dramatic"* — dramatic locations expose weak structure faster.
- *"Maybe I can crop out 60% later"* — only keep a crop-dependent frame if the crop still holds clean resolution and spatial logic.

## 3. Edge Integrity & Quick Flaw Gates

Mark as `Tier 2` (fixable) or `Drop` (unrecoverable) when spotting:
- Unintentional horizon slicing straight through human heads/shoulders.
- Structures or vehicles missing base support (bottom cut right at wheels/feet with awkward tension).
- Half a frame consumed by empty, textureless dark shadow or blown sky with no narrative justification.
- Equal left/right visual confusion with two competing focal subjects pointing away from each other.

## 4. Anti-Swap & RAW Exposure Verification Protocol

Before finalizing any batch cull (>5 photos):

- **One image per call**: Never bundle 10+ JPEGs into a single vision prompt for per-photo scoring or captions; neighbor frames silently swap bindings. Run `1-by-1` calls and re-verify every final shortlisted frame `1-by-1` (`0` mismatches).
- **Timestamp burst clustering**: Group chronologically using EXIF capture gaps (`<=90–120s`), and also compare new candidates against any previously reviewed select set so burst siblings are labeled explicitly instead of counted as new scenes.
- **RAW exposure fairness**: Distinguish genuine unrecoverable clipping from highlight-preserving `-0.7` to `-1.7 EV` spot-metered RAWs. Use `prep_previews.py` (gentle non-clipping `gamma=1.32` lift on dark previews `<72` mean luma) or dampened Lightroom `Auto Tone` (`55–65%` strength, `Vibrance: 0`, `Saturation: 0`) before rejecting strong compositions as "dead black."

## 5. Technical Limit Reminder

Always note that AI preview culling cannot replace human 100% zoom checks for critical focus, slight shutter shake, and fine shadow noise before permanently deleting RAW originals.
