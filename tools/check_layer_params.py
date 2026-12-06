"""0x07 layer directory of CD-ID 5944 (DB-REL 26): records, and parameter 0 against the highest road
class stored in each road layer. Usage: check_layer_params.py <track1.iso> <OpenCarin dir> [street sample step]"""
import struct, sys, collections

iso, oc = sys.argv[1], sys.argv[2]
step = int(sys.argv[3]) if len(sys.argv) > 3 else 1
sys.path.insert(0, oc)
from carin.parser.iso import open_image, CarinVolume
from carin.parser import cf1

vol = CarinVolume(open_image(iso))
vol.calibrate(32)
U = vol.sector_size
print(f'DB-REL {vol.db_rel}, subrel {vol.subrel}, unit {U}')

sb = vol.read_sectors(0, 1)
s0_off, s0_n = struct.unpack_from('>HH', sb, 8)
bid07 = struct.unpack_from('>I', sb, s0_off)[0]
rst_off, rst_n = struct.unpack_from('>HH', sb, 0x28)
T = {}
for k in range(rst_n):
    i, v = struct.unpack_from('>HH', sb, rst_off + 4 * k)
    T[i] = v
print(f'superblock S0 {{0x{s0_off:x}, {s0_n}}} record 0 = 0x{bid07:08x}; T[0x05]={T.get(5)} T[0x17]=0x{T.get(0x17,0):x} '
      f'T[0x18]={T.get(0x18)} T[0x19]={T.get(0x19)} T[0x1A]={T.get(0x1A)} T[0x1E]={T.get(0x1E)}')

b07 = vol.read_sectors(bid07 >> 8, bid07 & 0xFF)
print('0x07 header:', b07[:0x10].hex(' ', 2))
rec = T[0x18]
first = T.get(5, 0) + T.get(0x1A, 0)
print(f'records at +0x{first:x}, {rec} B')
types = {}
layers = []
for k in range(12):
    o = first + rec * k
    bid, x1, y1, x2, y2 = struct.unpack_from('>I4i', b07, o)
    params = struct.unpack_from('>%dH' % ((rec - 20) // 2), b07, o + 20)
    typ = None
    if bid:
        g = vol.read_sectors(bid >> 8, 1)
        typ = struct.unpack_from('>H', g, 4)[0]
    layers.append((k, bid, (x1, y1, x2, y2), params, typ))
    print(f'  rec {k:2d}: 0x{bid:08x} -> type {"-" if typ is None else hex(typ)}  root ({x1}, {y1}) .. ({x2}, {y2})  side {x2 - x1}  params {params}')
tr = first + rec * 12
print(f'trailer at +0x{tr:x}: {b07[tr:tr + T[0x19] - 12 * rec].hex(" ", 2)}')

# highest road class per tile type: S4 +0x10 & 0x0F over every segment (sentinel left out)
mx = collections.Counter()
hist = collections.defaultdict(collections.Counter)
ntiles = collections.Counter()
bad = 0
seen0 = 0
for b in vol.walk():
    if b.type > 3:
        continue
    if b.type == 0:
        seen0 += 1
        if seen0 % step:
            continue
    raw = vol.read_sectors(b.sector, b.length)
    try:
        buf = cf1.decode_block(raw, vol.layout, vol.db_rel, vol.subrel, U) if b.comp & 1 else raw
    except Exception:
        bad += 1
        continue
    off, n = struct.unpack_from('>HH', buf, 8 + 4 * 4)
    size = 30 if b.type == 0 else 24
    ntiles[b.type] += 1
    for k in range(n - 1):
        c = buf[off + size * k + 0x10] & 0x0F
        hist[b.type][c] += 1
print(f'decode failures: {bad}')
for t in sorted(hist):
    h = hist[t]
    print(f'type 0x{t:02x}: {ntiles[t]:,} tiles, {sum(h.values()):,} segments, classes {dict(sorted(h.items()))}, max {max(h)}')
