<!-- Draft comment for https://github.com/fdemusso/OpenCarin/issues/6 (not posted). Paste everything below this line. -->

## `+0x22` on three more discs (lugovskovp's fixtures), and `+0x2C` looks like the sector unit

I read the superblocks from the fixtures @lugovskovp linked above (`tests/fixtures/` in QGIS_VDO). Bytes `0x00`–`0x2F`:

```
CD-ID 20407, DB-REL 34   (DB34_0h_3A01h.bin)
00: 0000 0001 0012 0000 0060 0001 0000 0701
10: 000c 0011 0000 0201 0001 0022 0000 000c
20: 0001 0060 0068 001f 00a6 005d 0200 0001

CD-ID 19629, DB-REL 34   (carindb34_0h_6800h.bin)
00: 0000 0001 0012 0000 0060 0001 0000 0301
10: 000c 0009 0000 0101 0001 0022 0000 000c
20: 0001 0008 0068 001f 00a6 005d 0800 0001

CD-ID 16520, DB-REL 30   (carindb30_0h_9000h.bin)
00: 0000 0001 0012 0000 0034 0001 0000 0301
10: 000c 0014 0000 0101 0001 001e 0000 000c
20: 0001 0008 003c 001f 0094 00a0 0800 0001
```

### `+0x22`

| CD-ID | DB-REL | `+0x22` | `+0x2C` | Unit | subrel that decodes |
|---|---|---|---|---|---|
| 21708 | 34 | `0x0060` | `0x0200` | 512 | 9 |
| 20407 | 34 | `0x0060` | `0x0200` | 512 | not tested |
| 19629 | 34 | **`0x0008`** | `0x0800` | 2048 | not tested |
| 16520 | 30 | `0x0008` | `0x0800` | 2048 | not tested |
| 5944 | 26 | `0x0008` | `0x0800` | 2048 | 8 |

- **Two DB-REL 34 discs differ in `+0x22`** (`0x60` on 20407, `8` on 19629). So the field does not follow DB-REL, which is what this issue started from, now seen in the field itself.
- On all five discs `+0x22` is `0x60` with 512-byte units and `8` with 2048-byte units. If that holds, CD-ID 2952 and 21594 (2048-byte units, `calibrate()` = 8) have `8` there, and the 2007 BeNeLux CD (512-byte units) has `0x60` and needs subrel ≥ 9. Both are easy to check for whoever has those discs.
- The fixtures are only the first 15–37 KB of each `carindb`, with no street tiles, so I could not run `calibrate()` on them. The last column is empty for that reason.

### `+0x2C` is the unit size, not a BLOCK_ID

`01-architecture.md` reads `+0x2C` on 21708 as `0200 0001` = "BLOCK_ID → sector 512, length 1". On the five discs above the first u16 is exactly the sector unit in bytes: `0x0200` where the unit is 512 and `0x0800` where it is 2048.

- The unit of 19629 and 16520 is visible in the fixtures themselves: the second block (`0000 0101 0013 …`, sector 1) starts at byte 2048. On 20407 byte 4096 holds `0000 0803 …`, sector 8, so 512.
- The BLOCK_ID reading fails on CD-ID 5944: `0800 0001` would be sector 2048, length 1, but unit 2048 of that disc lies in the middle of an 8-unit `0x0F` block (sector 2045), and the bytes there are not a block header.

If this holds on your other discs, `CarinVolume` can read the unit from `+0x2C` and keep `probe_sector_size` as a cross-check, the same way as for `+0x22`.
