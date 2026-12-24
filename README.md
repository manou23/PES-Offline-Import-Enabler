# PES Offline Import Enabler

A community research project for **offline PES 2021 save and Option File inspection** on PS4. The first validation target is **CUSA18740, game update 1.08, GoldHEN**.

## Project goals
- Inspect Apollo-exported ZIP backups without modifying them.
- Inventory PES-related files such as `EDIT00000000`, `.ted`, `.ced`, images and archives.
- Validate archive structure, report file sizes and SHA-256 hashes.
- Preserve an untouched backup and produce a separate working copy.
- Research documented, legitimate offline import workflows and compatible save formats.
- Add support for other PES 2021 title IDs only after testing.

## Important limitations
This project does **not** impersonate PSN, forge PSN authentication, provide fake online status, access PSN services without authorization, or patch game executables to defeat authentication. A local save-management utility cannot by itself remove an in-game PSN requirement.

It also does not claim that `.ted` or `.ced` files can simply be renamed or wrapped in a PKG. These formats must be understood and validated first. A PKG is an installer container, not a magic conversion format.

## Current status
**Phase 2 — read-only format inspection.** The tools inventory Apollo ZIPs and WEPES folders, inspect documented TED header fields, and inspect the documented count table in a decrypted PES EDIT payload. They do not decrypt PS4 save containers or write game data.

## Quick start
Requires Python 3.10+.

```bash
python tools/inspect_backup.py /path/to/apollo-backup.zip --json report.json
python tools/inspect_option_file.py /path/to/WEPES --json option-report.json
python tools/inspect_option_file.py /path/to/option-file.zip --json option-report.json
python tools/inspect_edit_data.py /path/to/decrypted/data.dat --json edit-report.json
```

The tools are read-only. They do not extract, rewrite, resign, decrypt, or install saves. The EDIT header inspector requires an already-decrypted PES payload (commonly named `data.dat`); it does not decrypt Apollo/PS4 save containers. Header counts are only a structural hint, not proof that the payload is complete or accepted by the game. TED validation checks the documented PES 2021 header only. CED files are classified as competition exports, but their internal format is not yet parsed.

## Safety
- Keep the original Apollo ZIP unchanged.
- Work on a duplicate.
- Never share account IDs, console identifiers, or private save data publicly.
- Test any future save workflow on a disposable copy first.

## Roadmap
1. Read-only Apollo ZIP inventory and integrity report.
2. Format research and fixtures using legally distributable sample files.
3. CUSA18740 / 1.08 compatibility matrix.
4. Offline workflow documentation, only where verified.
5. Optional packaging of the **inspection utility** (not game content or authentication bypasses).

## Research notes
See [PES 2021 TED/CED and Apollo format research](docs/option-file-format-research.md), [EDIT00000000 save-layer analysis](docs/edit-save-analysis.md), and [EDIT format research](docs/edit-format-research.md) for evidence and confidence levels.

## Contributions
Please include reproducible test cases and distinguish confirmed behavior from hypotheses. Do not submit proprietary game files, copyrighted Option Files, account tokens, or PSN credentials.
