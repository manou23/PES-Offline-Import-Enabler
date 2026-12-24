# EDIT00000000: PS4 save container vs PES edit payload

## What the Apollo screen establishes

The supplied console photo shows Apollo listing two PES 2021 Season Update save entries:
- `EDIT00000000`
- `SYSTEM00000000`

The photo is cropped before the full title ID / account metadata, so it does not independently establish the CUSA identifier, save format, encryption state, or file contents.

## Two different layers

### Layer A — PS4 save container

Apollo manages PS4 save-game containers. Its documented workflow distinguishes encrypted saves under `PS4/SAVEDATA/<account-id>/` from decrypted working saves under `PS4/APOLLO/`. Apollo can export decrypted save files and import decrypted files into a save.

A valid PS4 save container may include metadata and integrity/authentication material in addition to the game's own payload. Editing the container bytes directly is not the same as editing PES data.

### Layer B — PES edit payload

The PES community's partial EDIT-file reference identifies `EDIT00000000` as the edit file and states that it is encrypted. The decrypted data model contains sections for players, appearances, teams, managers, competitions, stadiums, team-player relations, and game plans. The published mapping is explicitly work in progress.

This project must not assume that the raw PS4 save file and the PES edit payload are byte-for-byte identical.

## Conservative workflow for future testing

1. Keep the original Apollo export untouched and make a second working copy.
2. Use Apollo's documented export-decrypted-files operation on the PES EDIT save, if available for that save.
3. Inventory the exported files and metadata; do not publish account IDs, user IDs, PARAM.PFD contents, or personal save data.
4. Identify which exported file is the PES edit payload using filename, size, and reproducible format evidence.
5. Only then test a read-only PES EDIT parser against legally distributable fixtures.
6. Do not write modified payloads back into a save container until the format, integrity handling, and restore path are independently verified.
7. Test restoration with a disposable save, never the only copy.

## Current project status

- Confirmed from photo: Apollo displays EDIT and SYSTEM entries for PES 2021 Season Update.
- Confirmed by Apollo documentation: decrypted save files can be exported and imported through Apollo's save-management workflow.
- Community-documented but incomplete: PES EDIT file is encrypted and has a partially mapped internal data structure.
- Not yet established: exact internal payload filename in this user's Apollo export, the encryption boundary for this specific PS4 save, CUSA18740 compatibility, or a safe round-trip write-back procedure.

## References

- Apollo Save Tool documentation: https://github.com/bucanero/apollo-ps4
- PES 2021 EDIT file research (work in progress): https://implyingrigged.info/wiki/Pro_Evolution_Soccer_2021/Edit_file
- Apollo developer discussion on exporting decrypted files and importing them into a newly created save: https://github.com/bucanero/apollo-ps4/discussions/26
