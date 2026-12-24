# Technical scope and compatibility

## Target device (initial test case)
- Console: PS4 with GoldHEN
- Game: PES 2021
- Title ID: CUSA18740
- Installed update: 1.08
- Backup source: Apollo Save Tool ZIP export

These values are the user's reported setup, not independently verified by this repository.

## File types: current confidence
- `EDIT00000000`: commonly used PES edit-data save filename; exact structure and signature requirements must be verified against a real backup.
- `.ted`: PES team export/import data. It is not a complete PS4 save by itself.
- `.ced`: extension encountered in PES-related edit workflows; its exact role depends on source/version and must be established from provenance and samples.
- `.cpk`: archive/container format used by PES content pipelines; a CPK is not automatically loadable from an arbitrary directory on PS4.
- `.pkg`: PS4 installation package format. Wrapping files in a PKG does not convert their internal format or make the game load them.

## Non-goals
- PSN emulation, impersonation, authentication bypass, or fake online presence.
- Circumventing account/licensing checks or defeating game executable protections.
- Redistributing proprietary game assets or copyrighted Option Files.
- Claiming compatibility without tests on the stated title ID and update.

## Validation plan
1. Inspect an Apollo ZIP without extraction or mutation.
2. Record exact filenames, sizes, checksums, and directory layout.
3. Compare only against legally distributable samples and documented format specifications.
4. Determine whether the backup is a raw export, a decrypted save, or a package containing additional metadata.
5. Document any supported offline import path with exact prerequisites and rollback steps.
6. If no legitimate offline path exists, report that limitation rather than simulating PSN.

## Data handling
Never commit real user save files, console/account identifiers, credentials, or copyrighted game data. Use synthetic fixtures for automated tests.
