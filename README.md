# PES Offline Import Enabler

A community research project for **offline PES 2021 save and Option File inspection** on PS4. The first validation target is **CUSA18740, game update 1.08, GoldHEN**.

## Project goals
- Inspect Apollo-exported ZIP backups without modifying them.
- Inventory PES-related files such as `EDIT00000000`, `.ted`, `.ced`, images and archives.
- Validate archive structure, report file sizes and SHA-256 hashes.
- Preserve an untouched backup and produce a separate working copy.
- Research a verified offline Option File-to-EDIT save transformation path, then evaluate installable packaging only if game-content overrides are proven.
- Add support for other PES 2021 title IDs only after testing.

## Important limitations
This project does **not** impersonate PSN, forge PSN authentication, provide fake online status, access PSN services without authorization, or patch game executables to defeat authentication. A local save-management utility cannot by itself remove an in-game PSN requirement.

It also does not claim that `.ted` or `.ced` files can simply be renamed or wrapped in a PKG. These formats must be understood and validated first. A PKG is an installer container, not a magic conversion format.

## Current status
**Phase 4 planning — offline Option File patch feasibility.** The tools inventory Apollo ZIPs and WEPES folders, inspect TED and decrypted EDIT headers, and validate component lengths and metadata in split PES save exports. They do not yet decrypt or re-encrypt PS4/PES save containers, modify EDIT data, or write game data.

The current feasibility decision and evidence are documented in [Option File to offline patch: feasibility and implementation plan](docs/option-file-patch-feasibility.md). The leading hypothesis is a transformed EDIT save, not a PKG that merely contains unchanged TED/CED files. A game update/FPKG overlay remains conditional on proving that the relevant data is loaded from install content.

## Quick start
Requires Python 3.10+.

```bash
python tools/inspect_backup.py /path/to/apollo-backup.zip --json report.json
python tools/inspect_option_file.py /path/to/WEPES --json option-report.json
python tools/inspect_option_file.py /path/to/option-file.zip --json option-report.json
python tools/inspect_edit_data.py /path/to/decrypted/data.dat --json edit-report.json
python tools/inspect_pes_save_parts.py /path/to/decrypted-save-parts --json save-report.json
```

The tools are read-only. They do not extract, rewrite, resign, decrypt, or install saves. The EDIT header inspector requires an already-decrypted PES payload (commonly named `data.dat`). The split-save validator checks the sizes and metadata in a folder containing `encryptHeader.dat`, `header.dat`, `description.dat`, `logo.png`, and `data.dat`. Neither tool decrypts Apollo/PS4 save containers or rebuilds a save. Header counts are only a structural hint, not proof that the payload is complete or accepted by the game. TED validation checks the documented PES 2021 header only. CED files are classified as competition exports, but their internal format is not yet parsed.

## Safety
- Keep the original Apollo ZIP unchanged.
- Work on a duplicate.
- Never share account IDs, console identifiers, or private save data publicly.
- Test any future save workflow on a disposable copy first.

## Roadmap
1. Read-only Apollo ZIP and WEPES inventory.
2. Read-only TED and decrypted EDIT header inspection.
3. Validate split-save component lengths and metadata, including serial length and reconstructed container size.
4. Implement container decryption/encryption only after licensing review and verified round-trip fixtures.
5. Add record-level EDIT parsing and build a CUSA18740 / 1.08 compatibility matrix using disposable saves.
6. Prototype Option File-to-EDIT transformation only after TED/CED structures and save round-trip behavior are independently validated.
7. Evaluate a title-compatible package only if evidence proves the required assets can be overridden in installed game content.

## Research notes
See [PES 2021 TED/CED and Apollo format research](docs/option-file-format-research.md), [EDIT00000000 save-layer analysis](docs/edit-save-analysis.md), and [EDIT format research](docs/edit-format-research.md), and [save container layout](docs/save-container-layout.md) for evidence and confidence levels.

## Contributions
Please include reproducible test cases and distinguish confirmed behavior from hypotheses. Do not submit proprietary game files, copyrighted Option Files, account tokens, or PSN credentials.
