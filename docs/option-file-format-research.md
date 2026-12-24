# PES 2021 Option File format research

This note separates documented facts from assumptions. It is not a claim that any file can bypass the game's own import checks.

## Findings

### Team exports: `.ted`

The community-maintained PES 2021 TEXPORT reference documents:
- an 80-byte header;
- a PES 2021 identifier beginning `18 00 01 00 50 00 00 00 94 39 00 00 74 27 00 00`;
- a 32-byte key field at offsets `0x30–0x4F`;
- an XOR-based masking scheme and a PES 2021 offset value of `0x15`.

The same reference explicitly says the format documentation is still a work in progress. We therefore currently validate only the header identifier and presence of the key region. We do **not** write or alter TED data, and we do not yet claim a verified decrypt/encrypt round trip.

Reference: https://implyingrigged.info/wiki/Pro_Evolution_Soccer_2021/Texport_(TED)

### Competition exports: `.ced`

PES community documentation identifies CED as competition export data, distinct from team TED exports. A PESGaming discussion describes it as competition information such as logo, name, and rules/balls. A PES 2021 installation guide also distinguishes importing TED team files from CED competition files.

The internal CED binary structure is not established by the sources reviewed here. The utility therefore classifies CED files but does not parse or modify their contents.

References:
- https://www.pesgaming.com/forums/threads/ced-files.105781/
- https://www.pesteam.it/2020/09/18/pes-2021-guida-installazione-patch-file-opzioni-ps4-pc/

### PS4 import path versus Apollo save management

Common PS4 Option File guides describe a USB drive with a `WEPES` folder and importing team/competition exports through PES's in-game Edit > Import/Export menus. These are game Option File assets, not ordinary PS4 save archives.

Apollo Save Tool documents a separate save-management workflow: decrypted PS4 saves are placed under `PS4/APOLLO/`, while encrypted saves use `PS4/SAVEDATA/<account-id>/`. Apollo supports save import/export, decryption and resigning. That does not establish that Apollo can import `.ted`/`.ced` files into PES or remove a PSN requirement enforced by PES's own menu.

References:
- https://github.com/bucanero/apollo-ps4
- https://www.vandal.elespanol.com/noticia/1350737992/efootball-pes-2021-season-update-como-instalar-option-file-en-ps4-tutorial/

## Engineering decisions

1. Keep the original Apollo ZIP unchanged.
2. Inventory the archive and the WEPES folder without extracting untrusted ZIP paths.
3. Classify `.ted`, `.ced`, and image assets separately.
4. Validate only the known TED header fields until a legally distributable sample and a reproducible round-trip test are available.
5. Do not fabricate a PSN session, modify game authentication, or claim an offline import path that has not been reproduced on the target console.

## Target compatibility

The initial test target remains the reported PS4 / PES 2021 CUSA18740 / update 1.08 / GoldHEN setup. No compatibility test on that console has yet been performed by this project.
