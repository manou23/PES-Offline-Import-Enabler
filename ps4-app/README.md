# PES 2021 Mod Manager — PS4 Homebrew shell

Target profile: PS4 firmware 13.50, GoldHEN 2.4b18.13, PES 2021 EU (CUSA18740 / update 1.08).

This is the first native application shell, not an installer or a save editor yet.

## Current implementation
- SDL2-based PS4 application entry point.
- DualShock 4 navigation through SDL game-controller events.
- Read-only USB root discovery for `/mnt/usb0` and `/mnt/usb1`.
- A simple bitmap-rendered English interface with USB 0 / USB 1 switching.
- Nested folder navigation, file sizes, refresh, parent-folder navigation, and USB0/USB1 switching.
- Symlink entries are excluded from the browser; file operations remain read-only.
- A deliberately read-only file listing foundation. No writes to game data or save containers.
- A generated 512×512 package icon; Arabic font support is a planned UI milestone.

## Build prerequisites
Install the OpenOrbis PS4 Toolchain and its SDL2 sample dependencies. Set `OO_PS4_TOOLCHAIN` to the toolchain root, then run:

```sh
cd ps4-app
make
```

The Makefile follows the upstream OpenOrbis SDL2 sample packaging flow. It produces a homebrew PKG only when the complete toolchain, SDL2 libraries, packaging utilities, and required modules are installed. A GitHub source commit is not itself an installable PKG.

## Safety and compatibility
- The app does not access PSN, spoof online status, patch the game executable, or bypass console security.
- The initial USB browser is read-only. Save import/export and EDIT modification are intentionally disabled until their formats and safe write/rollback process have reproducible tests.
- Firmware 13.50 and GoldHEN 2.4b18.13 are the intended test profile, not a claim that a PKG has already been tested on a physical console.
- Keep original saves. Test future write operations only on disposable copies.

## Next milestones
1. Confirm the app boots and controller input works on the target console.
2. Add a read-only browser for recognized PES save/Option File structures.
3. Implement backup/restore with integrity checks and explicit confirmation.
4. Add supported Option File import workflows.
5. Implement record-level EDIT editing only after verified format documentation and round-trip fixtures.
