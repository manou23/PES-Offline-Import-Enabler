# PES save container layout and validation notes

Public PES 2016–2021 save-format research describes the following container layout:

| Component | Size / source |
|---|---|
| Encryption header | 320 bytes |
| File header | 208 bytes for PES 2018+ |
| Description | Size declared in file header |
| Logo | Size declared in file header |
| Data payload | Size declared in file header |
| Serial | UTF-16LE code units; declared length × 2 |

The decrypted 208-byte file header contains little-endian 32-bit sizes at offsets 64, 68, 72, and 76 for data, logo, description, and serial length. It also contains a 32-byte file type label at offset 144 and a 32-byte game-version label at offset 176.

The total container length is described as:

`320 + 208 + description_size + logo_size + data_size + serial_length * 2`

A separate PES 2021 reverse-engineering repository reports that the encryption header contains a SHA-512 digest of the data block and that the game checks it at load time. This conflicts with the older pesXdecrypter description, which says the header hash appears not to be checked by the game. Treat the hash behavior as unresolved and version-dependent until verified against a CUSA18740 / update 1.08 save. Never edit the data block on the assumption that the hash can be ignored.

References:
- https://github.com/felipemikeias/pes21-ml-editor/blob/main/docs/SAVE_FORMAT.md
- https://github.com/leo-grayrat/pes-file-reader

## Project implementation

`tools/inspect_pes_save_parts.py` checks a folder of already-separated save parts:
- expected component names and fixed header sizes;
- data/logo/description lengths against the decrypted file header;
- optional serial length if `serial.dat` is present;
- file type and game-version labels.

It does not decrypt the 320-byte encryption header, derive keys, verify the cryptographic hash, encrypt any component, or rebuild a PS4 save. The public-domain pesXdecrypter project documents a decryption/encryption workflow for PES 2016–2020; its public-domain notice explicitly excludes the bundled MT19937 source file. Any future implementation must independently respect that separate license and prove compatibility with PES 2021 1.08. A passing report is a structural consistency check only.

## Important distinction for Apollo

Apollo's save-management export and a PES editor's split/decrypted component folder are not necessarily the same representation. Do not rename an Apollo-exported file to `header.dat` or assume its bytes match this format. First identify the actual files produced by the selected Apollo export operation and classify them read-only.

## Validation gate

Before any write-back implementation:
1. Verify the exact export representation and file boundaries.
2. Obtain legally distributable fixtures and verify parsing independently.
3. Confirm a complete decrypt/re-encrypt byte-for-byte round trip with known-good files.
4. Restore only to a disposable save and verify in game.
5. Keep the original EDIT and SYSTEM saves untouched.

No PS4 save round-trip has been performed by this repository.
