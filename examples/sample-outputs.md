# Sample Outputs (Synthetic / Desensitized)

All filenames and scenes below are synthetic examples illustrating the exact output formats produced by the three skills in `documentary-order` mode.

---

## 1. Single-Photo Critique (`photo-critique`)

**Input**: `IMG_0042.ARW` (`35mm`, `f/5.6`, `1/320s`, `ISO 100`, `-1.0 EV` spot-metered raw preview)

- **Verdict, Scores & Style Mode**: `Promising with Fixable Flaws` | **`3.5 → 4.0`** (`documentary-order`) — Strong diagonal morning light across a shaded storefront and walking commuter, held back only by a clipped corner sign and dark spot-metered shadows.
- **Strengths**:
  - `light_texture`: Sharp morning sunbeam slices the street cleanly, separating sunlit painted lane lines from the shaded facade.
  - `moment_emotion`: Walking figure strides across the beam boundary with a crisp elongated shadow.
  - `color_restraint`: Warm camel tote and muted red storefront fascia sit naturally against cool neutral asphalt.
- **Flaws / Risks**:
  - `hard_edge_cut`: Glowing shop sign clipped halfway off the upper-right corner.
  - `dead_black_blown`: Storefront interior reads near-black straight out of camera (note: likely recoverable because of `-1.0 EV` spot metering rather than true clipping).
- **Dual-Lens Read**:
  - *Clean Structure Lens*: Flags the clipped top-right sign and uneven left margin; calls for a light trim before final selection.
  - *Documentary Presence Lens*: Champions the unrepeatable light geometry, stride timing, and honest street clutter.
- **Action Plan**:
  1. **Worth editing?** Yes — strong potential to reach `4.0`.
  2. **Crop & Geometry**: Keep `3:2`; trim upper-right corner slightly (or use Remove tool) to eliminate the half-cut sign while preserving full bottom lane lines.
  3. **Tone-First Color**: Lift shadows gently (`+30` to `+45`) so the facade stays legible without flattening into HDR; neutralize slight magenta tint; keep midtones airy and vignette minimal (`0` to `-5`).
  4. **Verification**: Check critical focus on the walker at 100% zoom before final export.

---

## 2. Two-Round Editorial Cull (`photo-culling`, 1-by-1 Protocol)

**Workflow**: `prep_previews.py` extracted orientation-corrected previews (gamma-lifting dark `-1 EV` frames) and clustered bursts (`<=90s`). Every frame was scored **1 image per call**, then shortlisted winners were re-verified `1-by-1` (`0` mismatches).

### Batch Summary
`12` unique frames reviewed → **`2` Tier 1 Keep** | **`3` Tier 2 Fixable** | **`7` Drop / Redundant**

### Burst Tie-Breaker Table

| Burst Group | Winner | Dropped Runner-Up(s) | 1-Line Comparative Rationale |
| :--- | :--- | :--- | :--- |
| `G002` (Harbor pier, 4s apart) | `IMG_0104.ARW` (`4.0`) | `IMG_0102.ARW`, `IMG_0103.ARW` | `0104` clears the passing ferry from the angler's rod; `0102–0103` have mast-to-head tangents. |
| `G005` (Crosswalk, 1.5s apart) | `IMG_0118.ARW` (`3.5 → 4.0`) | `IMG_0117.ARW` | `0118` captures clean leg separation in mid-stride with zero half-cut passerby at left edge. |

### Selected Picks

| File | Tier | Score | Note |
| :--- | :---: | :---: | :--- |
| `IMG_0104.ARW` | `Tier 1` | `4.0` | Clean concrete pier geometry, quiet slate harbor, lone angler clearly separated. |
| `IMG_0121.ARW` | `Tier 1` | `4.5` | Cobalt playground court lines + boy peering from dark metal slide; razor-clean edges. |
| `IMG_0118.ARW` | `Tier 2` | `3.5 → 4.0` | Trim top-right clipped sign; recover `-1 EV` storefront shadows lightly. |

---

## 3. Series Sequencing & Flaw Audit (`photo-series-coach`)

### 6-Frame Sequence

| # | File | Scale | Role | Continuity Note |
| :---: | :--- | :---: | :--- | :--- |
| 01 | `IMG_0101.ARW` | Wide | `Opener` | Cool overcast concrete harbor establishes calm documentary baseline. |
| 02 | `IMG_0104.ARW` | Wide | `Anchor` | Same coastline with solitary angler; introduces human scale. |
| 03 | `IMG_0109.ARW` | Close-up | `Detail Pause` | Weathered painted pier numeral and barnacle waterline; visual breath. |
| 04 | `IMG_0118.ARW` | Medium | `Light Peak` | Warm diagonal morning beam transitions from harbor fog into street life. |
| 05 | `IMG_0121.ARW` | Medium | `Graphic Peak` | Saturated cobalt geometry punctuated by child's gaze. |
| 06 | `IMG_0130.ARW` | Wide | `Closer` | Pulled-back dusk horizon echoing the opening water plane. |

### Recurring Flaw Drill (from dynamic `build_gallery.py` tag counts)
- **Top 2 Bottlenecks**: `hard_edge_cut` (60%) and `clutter_blocks` (52%).
- **One-Walk Drill**: Before pressing the shutter on your next 20 frames, run a 1-second four-edge patrol—check (1) base support under every wheel/foot/pillar, and (2) no half-sliced poles or signs touching the frame border.
