<!-- Draft reply for https://github.com/fdemusso/OpenCarin/issues/1 (not posted). Paste everything below this line. -->

@lugovskovp, about the US disc (CD-ID 5944). A small correction first: it is DB-REL **26**, not 20.

I can't share the image or the `carindb` file: the map data is Navtech's and still under copyright. What I can share is everything I worked out from it. The notes and the code are public now (MIT): https://github.com/daglitch/CARiN_P38. The details are in [`carin-disc-findings.md`](https://github.com/daglitch/CARiN_P38/blob/main/carin-disc-findings.md). Short answers to your three questions:

**BBOXes**
- One quadtree for the whole disc. Every layer in `0x07` has the same root square: corner (1,240,326,144, −171,088,640), side 671,088,640 = 5 · 2^27, covering North America. Only `0x1E` has a root of its own (side 3 · 2^28).
- Every tile is a cell of that quadtree: its side is root / 2^k and its corner is a multiple of its own size from the root corner. Tiles are 1:1 or 2:1.
- Street tiles (`0x00`) sit in a 512² grid of `0x09` cells, `0x06` in 256², `0x03` / `0x02` / `0x01` in 128² / 64² / 32².
- `0x07` records are 24 bytes at this DB-REL (two parameters, not four). I'm posting the full table in #20.

**Country names and codes**
- There are no per-state records. `0x0A` holds a single country, the United States: one 44-byte record, COUNTRY_ID `0x00E0`, no COVERAGE or ISO-code field.
- The state lives in the city name: `san jose, ca`, `abbeville, al`. The city list covers the whole US, also where the disc has only major roads.
- The county is stored where the European discs have the post town (`0x0C` S0 `+4`, and S1 `+2` of the street tile's name section).

**Address search**
- The chain is the one in OpenCarin's docs: `0x0A` → `0x0D` city trie → `0x0C` city → `0x0F` street trie → `0x0E` street → S2 run in a `0x00` tile → `0x04` house numbers.
- Differences at DB-REL 26: trie records are 12 bytes; `0x0E` S1 is 4 bytes, not 6; `0x0E` S2 is 24 bytes; `0x06` POI records are 20 bytes.
- House numbers have the DVD layout. I'm opening a separate issue with the details and a left / right check against US Census data.

The repo also has a viewer that draws the decoded roads over OpenStreetMap, and a tool that builds a new disc of this format from OSM data. If a specific block or byte range would help your QGIS plugin, ask and I'll post the hex.
