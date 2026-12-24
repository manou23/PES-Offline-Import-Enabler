# Option File to offline patch: feasibility and implementation plan

## Target

- Game: eFootball PES 2021 Season Update
- Target title ID: CUSA18740
- Reported game update: 1.08
- Console environment: PS4 with GoldHEN
- Desired result: apply a user-owned Option File without entering the in-game Import/Export workflow.

This document is a feasibility plan, not a claim that a working PKG or PS4 patch already exists.

## What the public evidence supports

1. A conventional PS4 Option File uses a `WEPES` directory containing team exports (`.ted`), competition exports (`.ced`) and image assets. The game imports these through Edit > Import/Export.
   - https://www.vandal.elespanol.com/noticia/1350737992/efootball-pes-2021-season-update-como-instalar-option-file-en-ps4-tutorial/
   - https://www.pesteam.it/2020/09/18/pes-2021-guida-installazione-patch-file-opzioni-ps4-pc/

2. Team and competition imports are separate operations. The team import applies player/team data and may overwrite same-named images; competition imports use CED files and image overwrite settings.
   - https://www.pesteam.it/2020/09/18/pes-2021-guida-installazione-patch-file-opzioni-ps4-pc/

3. The persistent edited game data is associated with the EDIT save layer. A PC community tool can import certain tactics into EDIT00000000, but its author explicitly marks it PC-only and says it does not support TED files exported by the in-game editor. It is not evidence of a PS4-compatible TED-to-EDIT converter.
   - https://evoweb.uk/threads/pes-2020-tactics-discussion-real-teams-thread.80854/page-21

4. PS4 PKG and FPKG are installation containers with title/update compatibility requirements; a PKG wrapper does not itself convert TED/CED semantics into game data. The usual installation ordering is base game, update, then DLC.
   - https://consolemods.org/wiki/PS4%3AHow_to_Install_PKG_Files

## Important distinction: two possible patch architectures

### A. Save-data installer (preferred first feasibility target)

Convert/import the Option File's semantic data into a valid PES EDIT save, then provide a safe way to place that save into the user's own console profile.

This requires:
- understanding TED records and their mapping to PES team/player records;
- understanding CED records and image asset references;
- parsing the target EDIT payload at record level;
- understanding the PS4 save container and account-bound save handling;
- a verified decrypt/edit/re-encrypt round trip for the exact game version;
- a disposable-save restore test on the target console.

This path would change user save data, not the installed game executable or content package. It is not yet implemented. Apollo's save-management features do not prove that it can translate TED/CED data or remove an in-game PSN gate.

### B. Game update / FPKG overlay

Package modified game content as a title-compatible update or add-on only if research proves the relevant Option File assets are actually loaded from install content and can be overridden there.

Before attempting this, establish:
- the exact content paths and formats used by CUSA18740 update 1.08;
- whether teams, competitions, kits, emblems and EDIT records are read from install content or the user save;
- the correct content ID, package type, version and dependency metadata;
- a reproducible, legally distributable test fixture and a no-op package validation.

No evidence reviewed so far establishes that the complete Option File can be applied by replacing game install files. Do not generate a dummy PKG and present it as functional.

## Engineering decision

Start with path A's read-only format research and record mapping. Do not write to an EDIT save or create an installable package until the relevant structures and round-trip behavior are proven. Keep original saves and game files untouched.

## Known blockers

- TED header inspection exists, but full TED semantic parsing and conversion are not implemented.
- CED's internal binary structure is not established in this repository.
- EDIT header inspection exists, but record-level parsing is not implemented.
- The PS4/PES save container has not been decrypted and re-encrypted in a verified round trip for CUSA18740 update 1.08.
- No target-console compatibility test has been performed.
- The user's reported PSN message has not been proven to be the only obstacle to a local save workflow.

## Next milestones

1. Add read-only TED structural research and test fixtures using only legally distributable or synthetic data.
2. Identify and document CED structure, or explicitly keep it unsupported until evidence exists.
3. Define EDIT record boundaries and create a read-only parser with synthetic fixtures.
4. Identify the exact Apollo export representation before any save-container work.
5. Build a save transformation prototype only after independent format validation and licensing review.
6. Evaluate PKG/FPKG packaging only if install-content override is supported by evidence.
7. Test only with disposable copies; never overwrite the user's sole working EDIT or SYSTEM save.

## Safety and scope

This project does not impersonate PSN, forge credentials, or bypass Sony account authentication. It focuses on offline transformation and installation of user-owned game data where technically supported. It does not distribute copyrighted Option Files or proprietary game assets.
