# Monster Patch 2027 save archive: first-pass forensic report

## Scope and handling

The supplied archive was inspected in place. The ZIP was CRC-tested and its members were read without extracting or changing the user's archive. No account identifier is reproduced in this report.

Archive: `[Telegram PlayStation Pulse] SaveData Monster Patch 2027.zip`

## Container inventory

- ZIP CRC test: passed.
- ZIP entries: 7 total (2 directory entries and 5 files).
- Root save directory: `14fd7d58_CUSA18740_EDIT00000000/`.
- Save payload: `data.bin` (10,995,540 bytes).
- `sce_sys/param.sfo`: present; PSF magic is valid.
- `sce_sys/keystone`: present (96 bytes).
- `sce_sys/icon0.png`: present (7,023 bytes; valid PNG signature).
- `sce_sys/sce_icon0png1`: present (116,736 bytes; not a PNG by its leading signature and not decoded here).

### PARAM.SFO fields

Read directly from the PSF index:
- `TITLE_ID = CUSA18740`
- `SAVEDATA_DIRECTORY = EDIT00000000`
- `MAINTITLE = Edit Data`
- `CATEGORY = sd`
- `FORMAT = obs`
- `ACCOUNT_ID`: present; intentionally redacted.

This establishes the save metadata's declared title ID and save directory. It does not establish that the target console will accept the save, that the account ownership is compatible, or that Apollo can import it without resigning.

## data.bin observations

- Size: 10,995,540 bytes.
- SHA-256: `9fb7a4ea3b8cdc4a457f5299fd73b7ac57356e8a6cbcd726309c4a1be3767f1f`.
- The first 16 bytes are `0e 00 00 00 50 00 00 00 04 c7 a7 00 cc 29 00 00`.
- A simple printable-ASCII scan finds 7,874 strings of four or more printable bytes. The strings include player-name-like text and club/country names.

The printable-string scan is heuristic only. It does not parse record boundaries, identify player IDs, validate transfer relationships, or prove the contents of kit and badge assets.

## Comparison with the supplied Eleven Patch Summer archive

Both ZIPs contain a single `data.bin` payload at the top level (Eleven) or under the CUSA save folder (Monster). Both payloads are 10,995,540 bytes, but their SHA-256 values differ:

- Monster: `9fb7a4ea3b8cdc4a457f5299fd73b7ac57356e8a6cbcd726309c4a1be3767f1f`
- Eleven: `48f3e47c57f862b53f755cabc7d5e1e302537ed82092289c8488e6346b8161a8`

The Monster payload has 7,874 printable strings; the Eleven payload has 6,823 under the same simple scan. These counts do not measure patch quality, recency, or completeness. A different hash proves the payloads differ, not why they differ.

## What is not proven

This archive inspection does **not** establish:
- whether the save's cryptographic/authentication material is valid for the user's PS4 account;
- whether Apollo can import/resign it successfully;
- whether the target PES installation is exactly the required update/build;
- whether the 2027 transfers are complete or accurate;
- whether 2027 home/away/third kits, badges, competition logos, or stadium assets are included and active;
- whether any PSN-gated game menu can be used offline.

No files were written back to the archive, no save was resigned, and no console installation was attempted.

## Next engineering gate

Use the new read-only archive comparator:

```bash
python tools/compare_save_archives.py monster.zip eleven.zip --json comparison.json
```

The next real patch-development step is to obtain an independently decrypted, disposable PES save export or legally distributable EDIT fixture, identify the save-container/data boundaries, and validate the documented EDIT header before attempting any record-level interpretation. Do not attempt to rewrite the unknown payload or package it as a PKG until a verified decrypt/encrypt round trip and disposable-save restore test exist.
