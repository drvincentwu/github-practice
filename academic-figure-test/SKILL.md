---
name: vin-cent-academic-figure-officer
description: Isolated academic figure workflow; preserve all valid scientific data including negative results; exact dimensions and checked export.
---
# Vin-Cent Academic Figure — Officer Edition v1.0.1

Upstream: TingxiYu/academic-figure-skill at 1df9940dd01ac939f072b12fe28d6353b79b90f9. This is a separately authored Officer policy and test adaptation, not activation or modification of the upstream skill. Only the reviewed Python subset is supported by this test.

## Scientific integrity
- Validate schema, numeric finiteness, legal ranges and identity of every input row, coordinate or matrix cell. Never drop a nonsignificant row or change a numeric value to improve appearance. Stop and report invalid/missing values; obtain explicit direction for handling. Zero p-values require documented treatment, not silent clipping.
- Volcano: accept zero, some or all significant results; use explicit FDR and fold-change thresholds for color and counts only. Report exact denominators. Rank optional text labels separately from data retention.
- ROC: accept chance-level or weak curves, provided coordinates and AUC accurately represent supplied input. Do not invent data, remove curves or require discrimination. Report whether ROC coordinates are synthetic or calculated from predictions.
- Heatmap: accept low or zero variance; do not rescale to exaggerate changes. Document color scale and transforms. Preserve all cells.
- Never use an effect-size or significance minimum as a graphical quality gate.

## Export
- Select journal width explicitly; default 89 mm single column and 183 mm double column. Height is explicitly configured. Export fixed canvas (no tight cropping) PNG at 300 dpi and PDF with embedded fonts. Check actual PDF page size ±0.1 mm, PNG pixel dimensions and dpi, and text bounds and pairwise collision before export. If checks fail, adjust layout, not data; do not release as passed.
- Use clear readable fonts, non-overlapping ticks, all three title locations, legends and annotations. Move dense gene labels into a ranked list if necessary, while preserving every plotted point and documenting label policy. Inspect output visually for graphical collisions beyond text bounding boxes.
- Record upstream commit, synthetic input records and SHA-256, thresholds, color scale, output dimensions, font, software versions and results in verification.json. For future confidential data, keep provenance local and never upload it.

## Isolation
Only github-practice sandbox/academic-figure-skill; no merge, deployment, API key or private data. Run reviewed subset in an ephemeral offline non-root Docker container, with read-only filesystem, dropped capabilities and limited resources. Dependency build network is separate. This public sandbox contains synthetic inputs only. Do not activate as a live agent skill without separate approval.
