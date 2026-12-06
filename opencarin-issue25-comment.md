<!-- Draft comment for https://github.com/fdemusso/OpenCarin/issues/25 (not posted). Paste everything below this line. -->

## DB-REL 26 (CD-ID 5944): `0x07` has no per-country section

On the DB-REL 26 CD the `0x07` block has **two** section descriptors, not three, and nothing in it has the shape of the 22-byte per-country records. So that section was added after DB-REL 26 (or exists only on multi-country discs; this disc has one country).

The block is one 2048-byte unit, and every byte is accounted for:

| Bytes | Content |
|---|---|
| `+0x00` | header: `0000 0201 0007 0000` |
| `+0x08` | two descriptors: S0 `{0x138, 39}`, S1 `{0x224, 3}` |
| `+0x10` | layer directory, 12 × 24 B (`T[0x05]` = 8, so the header ends at `+0x10`; see #20) |
| `+0x130` | 8-byte trailer `0001 0000 0000 0000` |
| `+0x138` | S0: 39 POI categories × 6 B, ends `0x222` |
| `+0x224` | S1: 3 TMC tables × 20 B, ends `0x260` |
| `+0x260` | `00e0 00e0 00e0`: three u16, one per TMC table (below) |
| `+0x266` | 39 NUL bytes: the empty names of the 39 categories |
| `+0x28D` | `united states\0` three times, one per TMC table; last non-zero byte at `0x2B5` |

A side result for S1 (the TMC table list, `01-architecture.md` §4.2 / §4.7), whose trailing fields are shown as "…" in the docs. The three records are:

```
02d6a801 0051 0001 028d 0100 00e0 0000 0260 0001
02d6a901 0061 0001 029b 0100 00e0 0000 0262 0001
02d6aa01 0191 0001 02a9 0100 00e0 0000 0264 0001
```

- `+0x08` is the offset of a name: `united states` for each table.
- `+0x10` / `+0x12` are an `{offset, count}` pair into the block: a list of `count` u16 at that offset. Here each list is one entry, `0x00E0`, the COUNTRY_ID. So a table can probably name several countries. It would be worth reading these two fields on a European disc, where one table may cover more than one country (or the count may differ).

Nothing new on the left-hand / island question from this disc: `0x0A +0x24` is 0 for the United States, as posted above.
