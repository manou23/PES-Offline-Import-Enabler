# PES 2021 EDIT payload format research

## Scope

This document records public format research used to implement a **read-only header inspector**. It does not claim that a PS4 Apollo save export is directly the same byte sequence as a PC EDIT file, nor that any parsed data is safe to write back to a console save.

## Decrypted payload header

The community EDIT-file mapping documents a 0x7C-byte header. The count fields used by `tools/inspect_edit_data.py` are 16-bit little-endian values at these offsets:

| Offset | Field |
|---|---|
| 0x60 | Player entries |
| 0x62 | Unknown A |
| 0x64 | Team entries |
| 0x66 | Manager entries |
| 0x68 | Stadium entries |
| 0x6A | Competition entries |
| 0x6C | Undocumented entries |
| 0x6E | Unknown B |
| 0x70 | Team-player table entries |
| 0x72 | Unknown C |
| 0x74 | Team game-plan entries |
| 0x76–0x7A | Unknown D–F |

The public mapping labels itself work in progress. The inspector therefore reads only these counters and applies broad sanity limits. It does not parse the record sections or infer player/team values.

Reference: https://implyingrigged.info/wiki/Pro_Evolution_Soccer_2021/Edit_file

## Save-container layer is separate

A separate public format description for PES saves documents a 320-byte encryption header, a 208-byte file header for PES 2018+, and separately encrypted description, logo, data, and serial blocks. It describes a stream cipher and block-key derivation. This is a distinct layer from the EDIT payload's internal record layout.

Reference: https://github.com/felipemikeias/pes21-ml-editor/blob/main/docs/SAVE_FORMAT.md

A public exploratory repository also describes PES 2021 EDIT/ML/BL save decryption and parsing, but its repository metadata does not declare a license. This project does not copy its source code. Its claims and implementation would require independent review and legally clear licensing before reuse.

Reference: https://github.com/leo-grayrat/pes-file-reader

## Implementation boundary

`tools/inspect_edit_data.py` expects an already-decrypted EDIT data payload (often called `data.dat`). It is not a PS4 save decryptor and does not process Apollo's encrypted save container. It only reads the header counters and emits a JSON/text report.

The parser's broad sanity limits are defensive heuristics, not official KONAMI limits. A passing result means only that the header length and selected counters look plausible.

## Next validation gates

1. Establish which file Apollo exports for the EDIT save and whether its decrypted output contains the PES save container or a raw payload.
2. Identify the container boundary and extract the data block using independently verified format code and fixtures.
3. Confirm the extracted block starts with the documented EDIT payload layout.
4. Add record-level read-only parsing against legally distributable test fixtures.
5. Only after a byte-for-byte round-trip and disposable-save restore test should any write-back workflow be considered.

No CUSA18740 / update 1.08 console round-trip has been performed by this project.
