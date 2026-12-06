<!-- Draft NEW issue for https://github.com/fdemusso/OpenCarin/issues (not posted).
     Suggested title: 0x04 house numbers on DB-REL 26: tile → 0x04 link, per-segment flag, and side A = left on 220,000 US sides
     Paste everything below this line as the body. -->

## Context

`03-road-network.md` §6.4 has the `0x04` layout verified on DVD 21708, and marks the left / right assignment as partial (ROAD-0049): 341 segments around Bari, with "other countries" and the cause of the ~9% exceptions not examined. Below is the same block on a DB-REL 26 CD from another supplier and continent (CD-ID 5944, Navtech 2002, California / Nevada), plus two links I did not find in the docs.

Code and tests: https://github.com/daglitch/CARiN_P38 (MIT), `csharp/tests/Osm2Carin.Tests/HouseNumberTests.cs`.

## 1. The layout is unchanged at DB-REL 26

All 20,702 `0x04` blocks of the disc:

- plain (CF=0), not CF=2 as on the DVD; each has exactly the units it needs;
- `+0x08` = `{0x10, n}`, `+0x0C` = BLOCK_ID of a `0x00` tile, then n records of 5 × u16;
- n = the tile's section 4 descriptor count (which leaves the sentinel out), on every block;
- 2.7 M records, 61% with numbers. Scheme 2: 1.62 M; scheme 1: 36,000. With scheme 2 a side keeps one parity on 99.997% of records and the two sides have opposite parities on 99.7%.

## 2. The tile points at its `0x04` block (not in §6.4)

On DB-REL 26 the link also runs forward, in the `0x00` tile header:

| Field | With house numbers (20,702 tiles) | Without (5,321 tiles) |
|---|---|---|
| `+0x54` u32 | BLOCK_ID of the tile's `0x04` block | 0 |
| `+0x70` u16 | `0x0101` (19 tiles: `0x0100`) | `0x0001` |

So the unit does not need to search for the `0x04` block of a tile. I have not checked these offsets on DB-REL 34.

## 3. A per-segment flag (not in §6.7)

In the 30-byte street S4 record of this disc, **`+0x1B` bit 0 = this segment's `0x04` record has numbers**. It is set on 1,657,361 / 1,657,361 segments with numbers and on no other segment.

## 4. Side A is the left side: US data against TIGER

Source: US Census TIGER/Line ADDRFEAT 2025 (public domain; per-edge address ranges for each side, the kind of data this disc was converted from). Each of the disc's own numbered segments in California and Nevada was matched to the TIGER edge of the same name under it (middle within 30 m, ends within 40 m), and TIGER's left / right numbers were interpolated to the segment's two ends.

Sample: every 8th `0x04` block, 168,614 segments, about 220,000 sides with a number on both the disc and TIGER.

| Question | Result |
|---|---|
| `(f0, f2)` = left of start → end, `(f1, f3)` = right | the side's parity matches the disc on **95.0%** of sides; with the sides swapped, on 5.1% |
| The numbers are the same addresses | on 98.2% of sides the TIGER range and the disc's range `f0..f2` (`f1..f3`) overlap to within 100 |
| Coverage | 77% of the sampled segments find a TIGER range (2002 geometry against 2025 streets) |

This agrees with your Bari result (91% / 95%) on a sample several hundred times larger, in another country, DB-REL and supplier. The 5% that disagree are about as many as yours, so they are probably not OSM errors. I have not looked at what they have in common.

Two limits of the method: the side test compares parity, so it only speaks for scheme 2; and it does not test which end is the start (your 97.6% result), only that the ranges are the same.

## 5. Writing them

A writer following §6.4 plus points 2 and 3 produces blocks that pass your own checker (`check_04_house_numbers.py`): 31,568 blocks all tied to street tiles, record count = S4 count in 200 / 200 sampled tiles, and 74,132 / 74,132 sampled `0x0E` S2 ranges equal to the envelope. The original disc scores 96.8% on that last rule, so the envelope rule has exceptions on DB-REL 26 as well.

Also at DB-REL 26: `0x0E` S1 records are 4 bytes (→ S2, run count, and `+3` = 1 when any run of the street has house numbers); S2 is 24 bytes.

## Not checked

- Whether the head unit uses `+0x54`, `+0x70` and the `+0x1B` bit, or only the back link. The disc built this way has not been tried in the car yet.
- The mixed scheme (`f4` = 1).
- DB-REL 34 for points 2 and 3.

Happy to turn any of this into a docs PR if you prefer.
