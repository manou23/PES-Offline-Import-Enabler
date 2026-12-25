# PES Offline Import Enabler

A community research project for **offline PES 2021 save and Option File inspection** on PS4. The first validation target is **CUSA18740, game update 1.08, GoldHEN**.

## Project goals
- Inspect Apollo-exported ZIP backups without modifying them.
- Inventory PES-related files such as `EDIT00000000`, `.ted`, `.ced`, images and archives.
- Validate archive structure, report file sizes and SHA-256 hashes.
- Compare two save archives to identify changed files and payload hashes.
- Preserve an untouched backup and produce a separate working copy.
- Research documented, legitimate offline import workflows and compatible save formats.
- Add support for other PES 2021 title IDs only after testing.

## Important limitations
This project does **not** impersonate PSN, forge PSN authentication, provide fake online status, access PSN services without authorization, or patch game executables to defeat authentication. A local save-management utility cannot by itself remove an in-game PSN requirement.

It also does not claim that `.ted` or `.ced` files can simply be renamed or wrapped in a PKG. These formats must be understood and validated first. A PKG is an installer container, not a magic conversion format.

## Current status
**Phase 3 — read-only save-container validation.** The tools inventory Apollo ZIPs and WEPES folders, inspect TED and decrypted EDIT headers, validate component lengths and metadata in split PES save exports, compare two save ZIPs, and validate the expected PS4 save ZIP structure and PARAM.SFO title ID. They do not yet decrypt or re-encrypt PS4/PES save containers, modify EDIT data, or write game data.

## Quick start
Requires Python 3.10+.

```bash
python tools/inspect_backup.py /path/to/apollo-backup.zip --json report.json
python tools/compare_save_archives.py /path/to/monster.zip /path/to/eleven.zip --json comparison.json\npython tools/validate_ps4_save_zip.py /path/to/apollo-edit-save.zip --title-id CUSA18740 --json save-structure.json
python tools/inspect_option_file.py /path/to/WEPES --json option-report.json
python tools/inspect_option_file.py /path/to/option-file.zip --json option-report.json
python tools/inspect_edit_data.py /path/to/decrypted/data.dat --json edit-report.json
python tools/inspect_pes_save_parts.py /path/to/decrypted-save-parts --json save-report.json
```

All tools are read-only. They do not extract, rewrite, resign, decrypt, or install saves. The archive comparison reports hashes, safe PARAM.SFO metadata (account IDs are redacted), and bounded printable-string samples from `data.bin`. Printable strings are heuristic evidence only: they do not prove transfers, kits, badges, or that one patch is newer. The EDIT header inspector requires an already-decrypted PES payload (commonly named `data.dat`). The split-save validator checks the sizes and metadata in a folder containing `encryptHeader.dat`, `header.dat`, `description.dat`, `logo.png`, and `data.dat`. Neither tool decrypts Apollo/PS4 save containers or rebuilds a save. Header counts are only a structural hint, not proof that the payload is complete or accepted by the game. TED validation checks the documented PES 2021 header only. CED files are classified as competition exports, but their internal format is not yet parsed.

## Safety
- Keep the original Apollo ZIP unchanged.
- Work on a duplicate.
- Never share account IDs, console identifiers, PARAM.PFD contents, or private save data publicly.
- Test any future save workflow on a disposable copy first.

## Roadmap
1. Read-only Apollo ZIP and WEPES inventory.
2. Read-only TED and decrypted EDIT header inspection.
3. Validate split-save component lengths and metadata, including serial length and reconstructed container size.
4. Validate PS4 save ZIP structure and compare known exports; establish reproducible CUSA18740 / 1.08 fixtures.
5. Implement container decryption/encryption only after licensing review and verified round-trip fixtures.
6. Add record-level EDIT parsing and a compatibility matrix using disposable saves.

## Research notes
See [PES 2021 TED/CED and Apollo format research](docs/option-file-format-research.md), [EDIT00000000 save-layer analysis](docs/edit-save-analysis.md), [EDIT format research](docs/edit-format-research.md), [save container layout](docs/save-container-layout.md), and [Monster Patch 2027 archive analysis](docs/monster-patch-save-analysis.md) for evidence and confidence levels.

## Contributions
Please include reproducible test cases and distinguish confirmed behavior from hypotheses. Do not submit proprietary game files, copyrighted Option Files, account tokens, or PSN credentials.
