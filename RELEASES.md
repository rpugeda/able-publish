# ABLE releases

Current release: **Application Version 1.0.0, Revision F**, Release Date December 22, 2026.
Documented release layout: `C:\Projects\ABLE\1.0.0\` (app\ = released runnable tree, deliverables\ = zips, docs, hashes).
Superseded versions: `C:\Projects\ABLE\_archive\ABLE\<version>\`. Working tree: `_dev\`. Default install: `C:\IPS\able`. The setup does not request administrator rights.

`Release-App.ps1` last wrote this table on 2026-12-06 03:05:53 for Revision C. This file now records Application Version 1.0.0, Rev A through Rev F, from `_dev\CHANGELOG.md`, the User Guide and Developer Guide revision history, `_dev\docs\REVISION_C.md` through `_dev\docs\REVISION_F.md`, `_dev\RELEASE.json`, and `_dev\packaging\README.md`. Put later remarks under Notes.

| Version | Revision | Released | Status | Where | Archive path | Source / contents | SHA-256 (main deliverable) |
|---|---|---|---|---|---|---|---|
| 1.0.0 | F | 2026-12-22 | Current | `_dev`; documented layout ABLE\1.0.0 | - | Application Version 1.0.0, Revision F. `_dev\RELEASE.json` stamps revision F, packaged 2026-12-22. Guides: `_dev\guides\ABLE_1.0.0_User_Guide.pdf` and `_dev\guides\ABLE_1.0.0_Developer_Guide.pdf`. Claims: `_dev\docs\REVISION_F.md`. | - |
| 1.0.0 | E | 2026-12-11 | Superseded | - | - | Application Version 1.0.0, Revision E. Default install `C:\IPS\able`. Claims: `_dev\docs\REVISION_E.md`. | - |
| 1.0.0 | D | 2026-12-07 | Superseded | - | - | Application Version 1.0.0, Revision D. Claims: `_dev\docs\REVISION_D.md`. | - |
| 1.0.0 | C | 2026-12-06 | Superseded | - | - | Release-App run ABLE_1.0.0_20261206-030551; `C:\Projects\_work_able_100\build\_dev\packaging\able_v1.0.0`; ABLE 1.0.0 Revision C | B5FD93C52E956923BFC42068BE5AEA786B2A769CA01A4C54FC11E246EA63D68A |
| 1.0.0 | B | 2026-12-05 | Superseded | - | ABLE\_archive\ABLE\1.0.0 | 1.0.0__released_revB | 46256994DE7474085147235F30FFCC4EF8C2A4FE0B9416A1CC9B14A5065C6403 |
| 1.0.0 | A | 2026-12-05 | Superseded | - | ABLE\_archive\ABLE\1.0.0 | 1.0.0__released_revA | 46256994DE7474085147235F30FFCC4EF8C2A4FE0B9416A1CC9B14A5065C6403 |

The SHA-256 values above are the Release-App hashes recorded on 2026-12-06: one hash for the Revision C deliverable, and one hash for the archived Revision A and Revision B builds. Revisions D, E, and F use a dash in that column.

## Revision summary

The User Guide and the Developer Guide list Version 1.0.0 and Rev A through Rev F. Rev F is the current revision.

| Application version | Revision | Date | Change |
|---|---|---|---|
| 1.0.0 | A | December 5, 2026 | First PDF edition. First Release-App release of ABLE 1.0.0. |
| 1.0.0 | B | December 5, 2026 | Final 1.0.0 window: size, filter field, column resize, splitter midpoint, text sizes, CLI `--format` / `--out`, re-shot figures. |
| 1.0.0 | C | December 6, 2026 | Theme crossfade, clamped tooltips, pixel-snapped text and lines, and inventory-only SNS, notation, and non-context rules. |
| 1.0.0 | D | December 7, 2026 | Theme timing, Use built-in on Layers 1–3, no file drag-and-drop, and Apply to BREX. |
| 1.0.0 | E | December 11, 2026 | Default install `C:\IPS\able` with no administrator rights. Theme fade 350 ms with slot-card lag. Shipped built-ins named. CLI `--out` rule. Tests 26/47. |
| 1.0.0 | F | December 22, 2026 | Covers and interior marks read Revision F. Layers says Evaluate. Export writes two HTML files. Tests 28/55. The guides ship as `pugeda.guides_able_v1.0.0.zip`. |

Revision F continues through the December 23, 2026 report presentation updates in `_dev\CHANGELOG.md`. The guide covers and the report run record keep Release Date December 22, 2026.

## Working tree (_dev)

- Guides **Revision F** (2026-12-22): Application Version 1.0.0, Revision F, Release Date December 22, 2026. See `_dev\docs\REVISION_F.md` for the current claims. The December 11 claim row stays in `_dev\docs\REVISION_E.md`. Default install `C:\IPS\able`. The setup does not request administrator rights.
- `_dev\docs` (last change 2026-12-23)
- `_dev\docs_pdf` (last change 2026-12-23)
- `_dev\guides` (last change 2026-12-23)
- `_dev\icon` (last change 2026-12-04)
- `_dev\packaging` (last change 2026-12-23)
- `_dev\source` (last change 2026-12-23)
- `_dev\Build-Able.ps1` (last change 2026-12-04)
- `_dev\CHANGELOG.md` (last change 2026-12-23)
- `_dev\guides_expected.txt` (last change 2026-12-23)
- `_dev\KIT_SHA256SUMS.txt` (last change 2026-12-23)
- `_dev\relB_out.zip` (last change 2026-12-05)
- `_dev\RELEASE.json` (last change 2026-12-23)
- `_dev\Publish-AbleRevisionF.ps1` (last change 2026-12-23)
- `_dev\tests_after2_ABLE_dev.txt` (last change 2026-12-05)
- `_dev\tests_after_ABLE_dev.txt` (last change 2026-12-05)
- `_dev\tests_before_ABLE_dev.txt` (last change 2026-12-05)
- `_dev\tests_geist_post_ABLE_dev.txt` (last change 2026-12-05)
- `_dev\tests_geist_pre_ABLE_dev.txt` (last change 2026-12-05)
- `_dev\tests_post1502_ABLE_dev.txt` (last change 2026-12-05)
- `_dev\tests_pre1502_ABLE_dev.txt` (last change 2026-12-05)

## Other archive folders
- (none)

## Release log
- 2026-12-05 01:29:50 run ABLE_1.0.0_20261205-012948 : released 1.0.0; ABLE 1.0.0 Revision A
- 2026-12-05 16:46:06 run ABLE_1.0.0_20261205-164604 : released 1.0.0; ABLE 1.0.0 Revision B
- 2026-12-06 03:05:53 run ABLE_1.0.0_20261206-030551 : released 1.0.0; ABLE 1.0.0 Revision C
- 2026-12-07 : ABLE 1.0.0 Revision D (`_dev\CHANGELOG.md`, `_dev\docs\REVISION_D.md`)
- 2026-12-11 : ABLE 1.0.0 Revision E (`_dev\CHANGELOG.md`, `_dev\docs\REVISION_E.md`)
- 2026-12-22 : ABLE 1.0.0 Revision F (`_dev\CHANGELOG.md`, `_dev\docs\REVISION_F.md`, `_dev\RELEASE.json`)

## Notes
- Current guide hashes are in `_dev\guides_expected.txt`: User Guide `ea30f3fa7b5e4e8967631748adc014d6407a0a1cb89402936dadb8081d4ad8fb`, Developer Guide `5747f02b0112c91f08df0fe1717821c6c293c54dddbe1a4a57ab83b8b536ccd3`.
- The Evaluation Logic Model is `_dev\guides\ABLE_1.0.0_Logic_Model.pdf`. Every page reads Application Version 1.0.0, Revision F, Release Date December 22, 2026. The book stays in the repository for intended readers.
- Carbon Black zip file names for Revision F start with `pugeda.`: `pugeda.able_v1.0.0.zip`, `pugeda.setup_able_v1.0.0.zip`, and `pugeda.guides_able_v1.0.0.zip`.
