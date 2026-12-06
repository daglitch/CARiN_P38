<!-- Draft comment for https://github.com/fdemusso/OpenCarin/issues/20 (not posted). Paste everything below this line. -->

## DB-REL 26 (CD-ID 5944, North America): layer directory, parameters, and a writer for `0x09`

The issue lists "DB-REL < 34 / CD discs: not re-checked". Here is the same index on the DB-REL 26 CD (2048-byte units, Navtech 2002). The layout is yours (`02-geo.md` §7.3) with a 24-byte record. Scripts and tests are in https://github.com/daglitch/CARiN_P38 (MIT).

### `0x07` layer directory

- Superblock S0 `{0x34, 1}`, record 0 = `0x00000201` = the `0x07` block (unit 2).
- `T[0x05]` = 8, `T[0x1A]` = 8, so the records start at `+0x10`. `T[0x18]` = **24**. `T[0x19]` = 296 = 12 × 24 + **8** (an 8-byte trailer, not 16). `T[0x17]` = `0x138` = S0.
- Trailer at `+0x130`: `0001 0000 0000 0000`.
- 11 records share one root: corner (1,240,326,144, −171,088,640), side 671,088,640 = 5 · 2^27. `0x1E` has a root of its own: corner (1,222,209,536, −305,306,368), side 805,306,368 = 3 · 2^28. Record 8 is all zero (no `0x1B` on this disc).
- The record → tile type order is the one your `dbq 0x21270` trace gives.

| Rec | Tile type | Param 0 | Param 1 | Cell side | Grid |
|---|---|---|---|---|---|
| 0 | `0x00` | 6 | 0 | 1,310,720 | 512² |
| 1 | `0x06` | 0 | 0 | 2,621,440 | 256² |
| 2 | `0x01` | 1 | 0 | 20,971,520 | 32² |
| 3 | `0x02` | 2 | 0 | 10,485,760 | 64² |
| 4 | `0x03` | 3 | 0 | 5,242,880 | 128² |
| 5 | `0x14` | 1 | 320 | 167,772,160 | 4² |
| 6 | `0x15` | 2 | 40 | 41,943,040 | 16² |
| 7 | `0x16` | 2 | 1 | 20,971,520 | 32² |
| 9 | `0x1C` | 2 | 120 | 41,943,040 | 16² |
| 10 | `0x1D` | 1 | 1200 | 335,544,320 | 2² |
| 11 | `0x1E` | 0 | 3000 | 805,306,368 | 1² |

### Param 0 = highest road class in the layer: holds, with different values

On this disc param 0 is **6 / 1 / 2 / 3** for `0x00` / `0x01` / `0x02` / `0x03`. Your DVDs and the `rpmod 0x7490c` fallback have 6 / 0 / 1 / 2. The data follows the disc's values (class = S4 `+0x10 & 0x0F`, sentinel left out):

| Type | Tiles read | Segments | Classes present | Max |
|---|---|---|---|---|
| `0x00` | 2,602 (1 in 10, CF=1 decoded) | 295,677 | 0–6 | 6 |
| `0x01` | 3,151 (all) | 75,041 | 0, 1 | 1 |
| `0x02` | 3,656 (all) | 183,139 | 0, 1, 2 | 2 |
| `0x03` | 5,496 (all) | 459,617 | 0, 1, 2, 3 | 3 |

So class ≤ param 0 on every segment and the maximum is reached in every layer, as on the DVDs. The coarse layers of this disc each keep one more class than the European ones. That makes param 0 a value the converter chooses per disc, and the firmware fallback only a default. Script: `tools/check_layer_params.py`.

### Param 1 on the area layers

1 / 40 / 120 / 320 / 1200 / 3000 for `0x16` / `0x15` / `0x1C` / `0x14` / `0x1D` / `0x1E`. This is the same series as on the DVDs, and the same order in which `dbq 0x5508` tries the layers. It is 0 on all road layers and on `0x06`. There are no params 2 and 3 at this DB-REL, which fits your finding that the reader copies only 24 bytes.

Param 0 on the area layers is 1, 2, 2, 2, 1, 0 for `0x14`, `0x15`, `0x16`, `0x1C`, `0x1D`, `0x1E`. Meaning unknown here too.

### `0x08` and `0x09`

- `0x08`: a block holds at most 4,092 entries (8 units). Larger grids continue in the next block, as on the DVDs.
- `0x09`: the largest S0 on the disc is 64 × 64 items.
- **Writer check.** I wrote the index from your description (`csharp/src/Osm2Carin.Core/Roads/Spatial.cs`). Given only the bboxes and BLOCK_IDs of the disc's 26,023 street tiles, it rebuilds all **9,073 `0x09` cell nodes of the street layer byte for byte** (`SpatialTests`). So these rules are enough to generate the blocks, not only to read them: item side = gcd of the clipped tile sides and offsets, S0 column-major, S1 in first-met order at the next 4-byte boundary, zero fill.
- Written this way for new OSM tiles, your `carin.parser.spatial` lookup finds every tile at its centre (75,900 / 75,900 on a California + Nevada build). It needed three constants changed for this DB-REL: `DIR_OFFSET` = `0x10`, `DIR_RECORD_SIZE` = 24, `DIR_SECTOR` = 2 (`tools/phase3a_check.py`). All three follow from the superblock and the record-size table as above.

### Not checked

- No firmware work on this side.
- Whether the head unit accepts an index written this way. A disc with rewritten `0x07` records 0, 2, 3, 4 and new grids is built but not yet tried in the car (Range Rover P38). I'll report when it is.
