<!-- Draft comment for https://github.com/fdemusso/OpenCarin/issues/22 (not posted). Paste everything below this line. -->

## DB-REL 26 (CD-ID 5944, US): the rest of the 56-byte `0x17` record, section 12, and an exact link between them

On this disc a point location also stores **which road segments leave it**, as (tile BLOCK_ID, S4 offset). That gives an exact test of the section 12 link, with no distances involved, and it shows what a triple means: **a segment names the location ahead of it**, and directions 6 / 7 say at which end of the segment that is.

Script: [`tools/check_tmc.py`](https://github.com/daglitch/CARiN_P38/blob/main/tools/check_tmc.py) (reads the disc with your `CarinVolume`). All 20 `0x17` blocks, 2,995 records, and every road tile of the disc (26,023 `0x00`, CF=1 decoded; 12,303 `0x01`–`0x03`).

### 1. `0x17` record at DB-REL 26 (56 B = `T[0x46]`)

Up to `+0x1B` it is your 100-byte layout. The rest:

| Offset | Field | Evidence |
|---|---|---|
| `+0x02` u8 | type | 0 area (8), 1 line (164), points: 2 (129), 10 (12), 26 (2,682) |
| `+0x0A` / `+0x0C` | lines: the names of the two directions | `WESTBOUND` / `EASTBOUND`, `SOUTHBOUND` / `NORTHBOUND` |
| `+0x0E` | parent area | set on 2,987 records, always an area of the table |
| `+0x10` | points: the **line** the point is on | a type-1 record of the table on 2,823 / 2,823 points |
| `+0x12` / `+0x14` | previous / next point | 5,318 / 5,318 links symmetric |
| `+0x18` / `+0x1A` | lines: first / last point | both are points of that line on 164 / 164; walking `next` from the first reaches the last on 155 (the other 9 have a first point with a `prev`, probably ring roads) |
| `+0x20` / `+0x24` u32 | X, Y of the location | 2,739 of 2,823 points |
| **`+0x28` u32** | **link A: BLOCK_ID of a `0x00` tile** | 2,566 points |
| **`+0x2C` u32** | **link B: BLOCK_ID of a `0x00` tile** | 2,558 points |
| **`+0x30` / `+0x32` u16** | **offsets of an S4 record in tile A / tile B** (decoded tile) | 5,120 of 5,124 are record starts |
| `+0x34` / `+0x36` u16 | points: → the two direction names again | all 2,823 points |

Not decoded: `+0x04` (u16: 0, 1, 2, 3, 6, `0xF1`), `+0x1C`, `+0x1E`.

The `0x18` index has one entry more than the table has blocks. The last entry is a closing one: (BLOCK_ID of the next table's first `0x17` block, or 0; last code + 1).

### 2. Section 12

- Only the street tiles have it: 5,244 of 26,023 `0x00` tiles, 130,533 triples. It is empty on all 12,303 `0x01`–`0x03` tiles.
- Directions: 6 (65,073), 7 (64,732), 8 (573). Direction 8 names only lines, as on your discs.
- `flags >> 10`: 0, 1, 2, 3, 6, 7.
- By road class: 38% of class 0 segments carry triples, 14% of class 1, 3% of class 2, almost none below.
- `flags & 0x3FF` holds **24 table ids**, all CC 1: LTN 1–8, 10–22, 25, 26, 29. Each sits in one metro area (LTN 3 around Philadelphia, 20 New York, 12 Houston …). The disc carries only three tables, so 61% of the triples (79,919) name a table that is not on it. This is the UK case of the 2007 CD again.
- Of the triples of the tables on the disc, 47,631 / 47,631 name an existing record. (The 2,828 "missing" ones are explained in 4.)

### 3. The exact link: what a triple means

For a point P with links A and B:

| Test | Result |
|---|---|
| The segment of link A names **P's next point** (`+0x14`) in section 12 | **2,565 / 2,565** |
| … and also names P's line (`+0x10`) | 2,564 / 2,565 |
| The segment of link B names **P's previous point** (`+0x12`) | **2,555 / 2,555** |
| … and also names P's line | 2,554 / 2,555 |
| The linked segment names P itself | 128 of 5,120 |

So link A is the first segment that leaves P towards the next point, link B the first one towards the previous point, and a segment names the point it leads **to**, plus the line. That is the usual TMC convention (the primary location is the one downstream). It also explains why your distance test found segments "between two TMC points rather than on one".

**Directions 6 and 7.** On those linked segments, with the named point's coordinates:

| Direction | The named point is on the side of the segment's … |
|---|---|
| 6 | **start** node: 2,419 of 2,457 (98.5%) |
| 7 | **end** node: 2,409 of 2,479 (97.2%) |

So 7 = the location is ahead when driving start → end, 6 = ahead when driving end → start. This is the disc-side evidence for TMC-0017, and it matches your firmware trace (the matcher returns endpoint A for type 6 and B for type 7). On a two-way segment at a point, the pattern is (6, one point), (7, the other point), (8, the line): 8 = both directions.

Geometry, for comparison with your figures: over 24,038 point triples, the distance from the record's point to the naming segment is 230 m (median), 86% under 1 km; a random point of the same table is 100 km away (0.12% under 1 km).

### 4. A labelling slip on the disc

The third table is filed as `0x191` (LTN 25) in `0x07` S1, `0x18` and `0x17 +0x14`, and its names are Honolulu (`I-H1`, `HI-92/NIMITZ HWY`). But the 215 street tiles of Hawaii name table **`0x1A1`** (LTN 26), and their 73 distinct codes are exactly the 73 point records of that table. The triples that do carry `0x191` lie in the Carolinas (codes 4558–4986 in a 1-in-6 sample of the tiles), whose table is not on the disc. So the Honolulu table is LTN 26 mislabelled as 25. Its records have no coordinates and no segment links, which may be why nobody noticed.

### Not done

- No firmware work. Deliverable 3 of this issue stays open.
- The bits of `flags >> 10`, and `+0x04`, `+0x1C`, `+0x1E` of the record.
- No `0x19` on this disc, so nothing on that link.
