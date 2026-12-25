# PS4 Homebrew prototype

This is the first native-app scaffold for the PES Offline Import Enabler. It is deliberately **read-only**.

## What this prototype does

- Checks a small set of candidate USB mount points (`/mnt/usb0` through `/mnt/usb7`).
- Lists top-level names only; it does not open, extract, rename, or modify user files.
- Writes a diagnostic text report under the app's writable `/data` area when available.
- Never writes to PES save directories or the USB device.

The mount-point list is provisional and must be confirmed on the target PS4/GoldHEN setup. A successful host-side compile does not prove the app launches or sees USB devices on-console.

## Build prerequisites

Install the OpenOrbis PS4 Toolchain and LLVM/Clang, then set:

```sh
export OO_PS4_TOOLCHAIN=/absolute/path/to/OpenOrbis-PS4-Toolchain
export PATH="$OO_PS4_TOOLCHAIN/bin/linux:$PATH"
```

Build the eboot:

```sh
cd native
make
```

Expected output: `eboot.bin`. The build intentionally does not generate a PKG yet: package metadata, icon assets, and an on-console launch test must be verified before publishing an installable package.

## Device validation checklist

1. Install only a package built from a verified toolchain release.
2. Launch on the user's PS4 (reported firmware 13.50 / GoldHEN).
3. Insert a USB drive containing harmless test files.
4. Confirm the report identifies the actual mount point and filenames.
5. Confirm no USB or PES save file was changed.

Do not test against the only copy of a real save. This prototype does not parse Apollo ZIP contents and does not import Option Files.
