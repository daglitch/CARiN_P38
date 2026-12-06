"""TMC on CD-ID 5944 (DB-REL 26): the 0x18 indexes, the 56-byte 0x17 location records, section 12 of the
road tiles, and the two links between them: a segment names the location ahead of it, and a point location
links to the first segment towards its next point (A) and towards its previous point (B).

Usage: check_tmc.py <track1.iso> <OpenCarin dir> [street tile sample step, default 1 = all]

Reads the disc with OpenCarin's CarinVolume (https://github.com/fdemusso/OpenCarin, MIT). Layouts follow
its docs (01-architecture.md §4.7, 03-road-network.md §6.7); what differs at DB-REL 26 is printed."""
import collections
import math
import random
import struct
import sys

iso, oc = sys.argv[1], sys.argv[2]
step = int(sys.argv[3]) if len(sys.argv) > 3 else 1
sys.path.insert(0, oc)
from carin.parser.iso import open_image, CarinVolume  # noqa: E402

vol = CarinVolume(open_image(iso))
vol.calibrate(32)
print(f'DB-REL {vol.db_rel}, subrel {vol.subrel}, unit {vol.sector_size}')
sb = vol.read_sectors(0, 1)
rst_off, rst_n = struct.unpack_from('>HH', sb, 0x28)
T = dict(struct.unpack_from('>HH', sb, rst_off + 4 * k) for k in range(rst_n))
REC = T[0x46]
print(f'RECORD_SIZE_TABLE[0x46] = {REC} (0x17 record)')
K = 2e9 / 360


def lonlat(x, y):
    lon = x / K - 30
    return (lon - 360 if lon > 180 else lon), y / K


def dist_km(a, b):
    (lo1, la1), (lo2, la2) = a, b
    return 111.2 * math.hypot((lo1 - lo2) * math.cos(math.radians((la1 + la2) / 2)), la1 - la2)


# ---- 0x07 section 1 -> 0x18 -> 0x17 -------------------------------------------------------------
b07 = vol.block(2).payload
s1o, s1n = struct.unpack_from('>HH', b07, 0x0C)
tables = {}          # table id -> {code: record dict}
fails = collections.Counter()
n17 = 0
for k in range(s1n):
    bid18, tab = struct.unpack_from('>IH', b07, s1o + 20 * k)
    p = vol.block(bid18 >> 8).payload
    o, n = struct.unpack_from('>HH', p, 8)
    assert struct.unpack_from('>H', p, 0x0C)[0] == tab
    ents = [struct.unpack_from('>IHH', p, o + 8 * i) for i in range(n)]
    recs = tables[tab] = {}
    last_code = 0
    for i, (bid, first, _) in enumerate(ents[:-1]):
        b = vol.block(bid >> 8)
        q = b.payload
        if b.type != 0x17: fails['0x18 entry is not a 0x17 block'] += 1
        so, sn = struct.unpack_from('>HH', q, 8)
        nxt, prv, t2, fc, lc = struct.unpack_from('>IIHHH', q, 0x0C)
        if t2 != tab: fails['0x17 +0x14 table'] += 1
        if fc != first: fails['0x18 first code != 0x17 +0x16'] += 1
        if nxt != ents[i + 1][0]: fails['0x17 next != next 0x18 entry'] += 1
        n17 += 1
        str0 = so + REC * sn

        def s(off, q=q, str0=str0):
            if not off: return None
            if not str0 <= off < len(q): fails['string pointer outside the string area'] += 1; return None
            return q[off:q.index(b'\0', off)].decode('latin-1')
        for j in range(sn):
            r = q[so + REC * j:so + REC * (j + 1)]
            f = struct.unpack_from('>16H', r)
            code = f[0]
            if code <= last_code: fails['codes not ascending'] += 1
            last_code = code
            x, y, ida, idb, offa, offb = struct.unpack_from('>IIIIHH', r, 0x20)
            recs[code] = dict(code=code, typ=r[2], b3=r[3], w4=f[2], road_no=s(f[3]), road_name=s(f[4]), name=s(f[5]), name2=s(f[6]),
                              parent=f[7], road=f[8], prev=f[9], next=f[10], w16=f[11], first=f[12], last=f[13], w1c=f[14], w1e=f[15],
                              x=x, y=y, ida=ida, idb=idb, offa=offa, offb=offb, dir1=s(struct.unpack_from('>H', r, 0x34)[0]),
                              dir2=s(struct.unpack_from('>H', r, 0x36)[0]))
        if lc != last_code: fails['0x17 +0x18 last code'] += 1
    # the last 0x18 entry closes the list
    print(f'table 0x{tab:03x} (CC {tab & 15}, LTN {tab >> 4}): {n - 1} blocks, {len(recs)} records; closing 0x18 entry = '
          f'(0x{ents[-1][0]:08x}, {ents[-1][1]}) vs last code {last_code}')
print(f'{n17} 0x17 blocks, {sum(len(r) for r in tables.values()):,} records')

# ---- the 0x17 record ------------------------------------------------------------------------------
st = collections.Counter()
typ_hist = collections.Counter()
w4_hist = collections.defaultdict(collections.Counter)
for tab, recs in tables.items():
    for c, r in recs.items():
        kind = 'area' if r['typ'] == 0 else 'line' if r['typ'] == 1 else 'point'
        typ_hist[(kind, r['typ'])] += 1
        w4_hist[kind][r['w4']] += 1
        if r['parent']:
            st['parent set'] += 1
            if recs.get(r['parent'], {}).get('typ') != 0: fails['parent is not an area of the table'] += 1
        if kind == 'point':
            st['points'] += 1
            ln = recs.get(r['road'])
            if ln is None or ln['typ'] != 1: fails['point +0x10 is not a line of the table'] += 1
            for a, b in (('prev', 'next'), ('next', 'prev')):
                if r[a]:
                    st['prev/next links'] += 1
                    if recs.get(r[a], {}).get(b) != c: fails['prev/next not symmetric'] += 1
            if r['x'] or r['y']: st['points with coordinates'] += 1
            if r['ida']: st['points with segment link A'] += 1
            if r['idb']: st['points with segment link B'] += 1
            if r['dir1'] or r['dir2']: st['points with direction names'] += 1
        if kind == 'line':
            st['lines'] += 1
            a, b = recs.get(r['first']), recs.get(r['last'])
            if a is None or b is None or a['typ'] < 2 or b['typ'] < 2: fails['line +0x18/+0x1A not points'] += 1
            else:
                if a['road'] != c or b['road'] != c: fails["line's first/last point not on it"] += 1
                if a['prev'] or b['next']: st['lines whose first has a prev or last has a next'] += 1
                # walk the chain
                n, cur = 1, a
                while cur['next'] and n < 10000: cur = recs[cur['next']]; n += 1
                if cur is not b: fails['chain from first does not end at last'] += 1
                st['points reached along lines'] += n
print('types (+0x02):', dict(sorted(typ_hist.items())))
print('+0x04 u16 by kind:', {k: dict(sorted(v.items())) for k, v in w4_hist.items()})
for k, v in sorted(st.items()): print(f'  {k}: {v:,}')

# ---- road tiles: section 12 ------------------------------------------------------------------------
tile_cache = {}


def tile(sector):
    if sector not in tile_cache:
        try:
            b = vol.block(sector)
            tile_cache[sector] = (b.type, b.payload) if b.type <= 3 and b.data is not None else (b.type, None)
        except Exception:
            tile_cache[sector] = (None, None)
        if len(tile_cache) > 4000: tile_cache.pop(next(iter(tile_cache)))
    return tile_cache[sector]


def segs(typ, p):
    """[(offset, s12 offset)] of the S4 records, and the S12 (offset, count)."""
    sec = [struct.unpack_from('>HH', p, 8 + 4 * i) for i in range(15)]
    size = 30 if typ == 0 else 24
    o4, n4 = sec[4]
    return [(o4 + size * k, struct.unpack_from('>H', p, o4 + size * k + 0x14)[0]) for k in range(n4)], sec, size


def seg_pts(p, sec, size, off):
    """Vertices (lon, lat) of the S4 record at off: start node, shape points, end node."""
    x1, y1 = struct.unpack_from('>ii', p, 0x44)
    o4, n4 = sec[4]
    frm, to, shape = struct.unpack_from('>HHH', p, off)
    k = (off - o4) // size
    end = struct.unpack_from('>H', p, off + size + 4)[0] if k + 1 < n4 else sec[7][0] + 6 * sec[7][1]
    uv = [struct.unpack_from('>HH', p, frm)]
    s7 = sec[7][0]
    if s7 <= shape <= end <= s7 + 6 * sec[7][1]:
        uv += [struct.unpack_from('>HH', p, o) for o in range(shape, end, 6)]
    uv.append(struct.unpack_from('>HH', p, to))
    return [lonlat(x1 + 64 * u, y1 + 64 * v) for u, v in uv]


res = collections.Counter()
dirs = collections.Counter()
tabs_seen = collections.Counter()
hi = collections.Counter()
by_dir_kind = collections.Counter()
by_dir_hi = collections.Counter()
ahead = collections.Counter()
by_class = collections.defaultdict(collections.Counter)
tiles_read = collections.Counter()
tiles_with = collections.Counter()
geo = []
seen0 = 0
rnd = random.Random(1)
point_lists = {t: [r for r in recs.values() if r['typ'] >= 2 and (r['x'] or r['y'])] for t, recs in tables.items()}
rand_d = []
for b in vol.walk():
    if b.type > 3: continue
    if b.type == 0:
        seen0 += 1
        if seen0 % step: continue
    typ, p = tile(b.sector)
    if p is None: res['tiles not decoded'] += 1; continue
    tiles_read[typ] += 1
    sg, sec, size = segs(typ, p)
    o12, n12 = sec[12]
    if n12: tiles_with[typ] += 1
    res['S12 entries (descriptor)'] += n12
    owned = 0
    for k in range(len(sg) - 1):                       # the last record is the sentinel
        off, a = sg[k]
        e = sg[k + 1][1]
        cls = p[off + 0x10] & 0x0F
        by_class[typ][(cls, e > a)] += 1
        if not (o12 <= a <= e <= o12 + 6 * n12) or (e - a) % 6:
            if e != a: res['S12 cover broken'] += 1
            continue
        for o in range(a, e, 6):
            d, code, fl = struct.unpack_from('>HHH', p, o)
            owned += 1
            dirs[d] += 1; tab = fl & 0x3FF; tabs_seen[tab] += 1; hi[fl >> 10] += 1
            r = tables.get(tab, {}).get(code)
            if tab not in tables: res['triples of a table not on the disc'] += 1; continue
            if r is None: res['triples naming a missing code'] += 1; continue
            res['triples resolved'] += 1
            kind = 'area' if r['typ'] == 0 else 'line' if r['typ'] == 1 else 'point'
            by_dir_kind[(d, kind)] += 1
            by_dir_hi[(kind, d, fl >> 10)] += 1
            if kind == 'point' and (r['x'] or r['y']) and typ == 0 and len(geo) < 400000:
                pts = seg_pts(p, sec, size, off)
                loc = lonlat(r['x'], r['y'])
                geo.append(min(dist_km(loc, q) for q in pts))
                ds, de = dist_km(loc, pts[0]), dist_km(loc, pts[-1])     # is the location on the end node's side, or the start's?
                if abs(ds - de) > 0.02: ahead[(d, 'end node side' if de < ds else 'start node side')] += 1
                rr = rnd.choice(point_lists[tab])
                rand_d.append(min(dist_km(lonlat(rr['x'], rr['y']), q) for q in pts))
    if owned != n12: res['S12 entries not owned by a segment'] += n12 - owned
print('\ntiles read:', dict(sorted(tiles_read.items())), ' with S12 entries:', dict(sorted(tiles_with.items())))
for k, v in sorted(res.items()): print(f'  {k}: {v:,}')
print('direction (+0):', dict(sorted(dirs.items())))
print('flags & 0x3FF:', {hex(k): v for k, v in sorted(tabs_seen.items())})
print('flags >> 10:', dict(sorted(hi.items())))
print('direction x kind:', dict(sorted(by_dir_kind.items())))
print('kind, direction, flags >> 10:', dict(sorted(by_dir_hi.items())))
print('point location vs the segment ends, by direction:', dict(sorted(ahead.items())))
for t in sorted(by_class):
    c = by_class[t]
    print(f'  type 0x{t:02x} segments with triples, by class:', {cl: f"{c[(cl, True)]:,}/{c[(cl, True)] + c[(cl, False)]:,}" for cl in range(7) if c[(cl, True)] + c[(cl, False)]})


def pct(v, q): v = sorted(v); return v[int(q * (len(v) - 1))] if v else float('nan')


if geo:
    print(f'geometry (street tiles, point locations, {len(geo):,} triples): distance from the record\'s point to the segment: '
          f'p50 {pct(geo, .5):.2f} km, p90 {pct(geo, .9):.2f} km, under 1 km {100 * sum(d < 1 for d in geo) / len(geo):.1f}%')
    print(f'  a random point of the same table: p50 {pct(rand_d, .5):.1f} km, under 1 km {100 * sum(d < 1 for d in rand_d) / len(rand_d):.2f}%')

# ---- 0x17 -> tile + segment, against section 12 -----------------------------------------------------
lk = collections.Counter()
lk_type = collections.Counter()
dloc = []
for tab, recs in tables.items():
    for c, r in recs.items():
        for which, bid, off in (('A', r['ida'], r['offa']), ('B', r['idb'], r['offb'])):
            if not bid: continue
            lk['links'] += 1
            typ, p = tile(bid >> 8)
            lk_type[typ] += 1
            if p is None: lk['link target not a decodable road tile'] += 1; continue
            if struct.unpack_from('>I', p, 0)[0] != bid: lk['BLOCK_ID length mismatch'] += 1
            sg, sec, size = segs(typ, p)
            o4, n4 = sec[4]
            if (off - o4) % size or not o4 <= off < o4 + size * (n4 - 1): lk['offset is not an S4 record'] += 1; continue
            k = (off - o4) // size
            a, e = sg[k][1], sg[k + 1][1]
            tr = [struct.unpack_from('>HHH', p, o) for o in range(a, e, 6)] if sec[12][0] <= a <= e else []
            named = {code: d for d, code, fl in tr if fl & 0x3FF == tab}
            want = r['next'] if which == 'A' else r['prev']
            what = 'next' if which == 'A' else 'previous'
            lk[f'link {which}'] += 1
            if want and want in named:
                lk[f'link {which}: the segment names the {what} point'] += 1
                lk[f'  link {which} -> direction {named[want]}'] += 1
                if r['road'] in named: lk[f'link {which}: and the line (+0x10)'] += 1
            else:
                lk[f'link {which}: the segment does NOT name the {what} point'] += 1
            if c in named: lk[f'link {which}: the segment also names the point itself'] += 1
            pts = seg_pts(p, sec, size, off)
            loc = lonlat(r['x'], r['y'])
            dloc.append(min(dist_km(loc, q) for q in pts))
            other = recs.get(want)
            if other and (other['x'] or other['y']) and want in named:
                oloc = lonlat(other['x'], other['y'])
                ds, de = dist_km(oloc, pts[0]), dist_km(oloc, pts[-1])
                if abs(ds - de) > 0.02:
                    lk[f'  direction {named[want]}: the named point is on the ' + ('end' if de < ds else 'start') + ' node side'] += 1
print('\n0x17 -> segment links:')
for k, v in sorted(lk.items()): print(f'  {k}: {v:,}')
print('  target tile types:', dict(lk_type))
if dloc:
    print(f'  distance from the location point to its linked segment: p50 {1000 * pct(dloc, .5):.0f} m, p90 {1000 * pct(dloc, .9):.0f} m, max {1000 * max(dloc):.0f} m')

print('\nFAILURES:', dict(fails) if fails else 'none')
