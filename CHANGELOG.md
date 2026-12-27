# Changelog

All notable changes to `photo-critique-skills` are documented in this file.

## [1.1.0] - 2026-12-27

### Added
- **1-Image-Per-Call Anti-Swap Protocol** across `photo-culling` and `photo-critique`: prevents silent neighbor filename-to-caption permutations that occur when packing 10+ images into one parallel vision turn, paired with programmatic EXIF timestamp burst clustering and a mandatory `1-by-1` shortlist verification gate.
- **Dual-Score Evaluation (`Current → Potential`)** on the `1.0–5.0` (0.5-step) scale in `photo-critique/SKILL.md` and `references/rubric.md`.
- **RAW Underexposure Protection**: distinguishes highlight-preserving `-0.7` to `-1.7 EV` spot-metered RAWs from true dead black, and recommends dampening Lightroom `Auto Tone` (`55–65%`, `Vibrance/Saturation: 0`) when calibrating base exposure prior to critique.
- **Airy/Natural Tone Calibration Reminder** in `rubric.md` and `photo-critique/SKILL.md` to avoid over-darkening midtones or heavy vignetting by habit.
- **`skills/photo-culling/scripts/prep_previews.py`**: stdlib-only preview preparation CLI (`exiftool` + `ffmpeg`) with EXIF orientation rotation, optional non-clipping dark-preview gamma lift (`gamma=1.32` when mean luma `<72`), exclusion manifest support, and timestamp burst grouping.
- **`skills/photo-critique/scripts/build_gallery.py`**: stdlib-only offline HTML gallery (base64-embedded WebP/JPEG thumbnails, `0` `file://` links, filter/sort/zoom UI) and dynamic Markdown summary builder supporting **`--lang en|zh`** and zero-dependency **`--demo`** mode.
- **`examples/sample-outputs.md`**: desensitized end-to-end sample outputs for all three skills.

### Changed
- Replaced the legacy `chunks of 10–15 photos` batching guidance in `photo-culling/SKILL.md` with the swap-proof `1-by-1` protocol.
- Updated `photo-series-coach/SKILL.md` Mode 3 to recommend dynamic tag/stat aggregation via `build_gallery.py`.
- Expanded `README.md` with an end-to-end quick-start workflow, CLI reference, and reliability notes.

## [1.0.0] - 2026-12-22

### Added
- Initial public release of `photo-critique`, `photo-culling`, and `photo-series-coach` skills with English references (`rubric.md`, `dual-lens.md`, `culling-checklist.md`, `field-and-sequencing-guide.md`) and optional stdlib `query_cases.py`.
