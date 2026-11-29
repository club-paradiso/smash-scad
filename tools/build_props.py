"""Street props, fences and moss flags -> patched into web/public/scad-savannah.json (keys pr, fn, mo).
Runs after build_buildings.py and changes nothing else in the file, so the buildings stay as they are.

Everything here is placed only where OSM maps it; nothing is placed by guess:
  pr: [[kind, x, z, height m (0 = not tagged), rotation deg (-1 = not tagged)], ...]
      kind 0 street lamp, 1 bench, 2 fountain, 3 monument or memorial, 4 traffic signals, 5 bollard
  fn: [[kind, height m (0 = not tagged), flat x,z...], ...]  kind 0 fence, 1 wall, 2 hedge, 3 retaining wall
  mo: indices into cc (lidar crowns) whose centre is inside a park or garden polygon (Savannah's squares).
      The game hangs Spanish moss on those crowns. That is a look, not data: lidar does not know the species.
The models drawn for each kind are generic (one lamp post, one bench...). Only positions, and height or
direction where OSM tags them, come from the map."""
import json, math, re
d = json.load(open('data/raw.json')); N = d['nodes']; W = d['ways']; NT = d.get('ntags', {})
lat0, lon0 = 32.0745, -81.0945
kx = math.cos(math.radians(lat0)) * 111320; kz = 110574
def P(q): return (round((q[1] - lon0) * kx, 1), round(-(q[0] - lat0) * kz, 1))
OUT = 'web/public/scad-savannah.json'
D = json.load(open(OUT))
sc = []
for b in D['b']:
    if b[0]:
        f = b[2]; n = len(f) // 2
        sc.append((sum(f[0::2]) / n, sum(f[1::2]) / n))
def near(c, r=500): return any((c[0] - s[0]) ** 2 + (c[1] - s[1]) ** 2 < r * r for s in sc)
def num(v):
    m = re.match(r'^\s*([0-9]+(?:\.[0-9]+)?)\s*(m)?\s*$', v or '')
    return float(m.group(1)) if m else 0
def kind(t):
    if t.get('highway') == 'street_lamp': return 0
    if t.get('amenity') == 'bench': return 1
    if t.get('amenity') == 'fountain': return 2
    if t.get('historic') in ('monument', 'memorial'): return 3
    if t.get('highway') == 'traffic_signals': return 4
    if t.get('barrier') == 'bollard': return 5
    return -1
pr = []
for i, t in NT.items():
    k = kind(t)
    if k < 0 or i not in N: continue
    x, z = P(N[i])
    if not near((x, z)): continue
    rot = num(t.get('direction')) if re.match(r'^\s*[0-9.]+\s*$', t.get('direction', '')) else -1
    pr.append([k, x, z, num(t.get('height')), rot])
pr.sort(key=lambda q: (q[0], q[1], q[2]))
FK = {'fence': 0, 'wall': 1, 'city_wall': 1, 'hedge': 2, 'retaining_wall': 3}
fn = []
for i, (refs, t) in W.items():
    k = FK.get(t.get('barrier'))
    if k is None: continue
    pts = [P(N[r]) for r in refs if r in N]
    if len(pts) < 2 or len(pts) != len(refs): continue
    if not any(near(q) for q in pts[::max(1, len(pts) // 4)]): continue
    fn.append([k, num(t.get('height'))] + [v for q in pts for v in q])
fn.sort(key=lambda q: (q[0], q[2], q[3]))
# crowns inside parks: point in polygon against every park ring, with a bounding-box prefilter
def inside(x, z, f):
    c = False; n = len(f) // 2; j = n - 1
    for i in range(n):
        xi, zi, xj, zj = f[i * 2], f[i * 2 + 1], f[j * 2], f[j * 2 + 1]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi: c = not c
        j = i
    return c
parks = [(min(f[0::2]), max(f[0::2]), min(f[1::2]), max(f[1::2]), f) for f in D['p'] if len(f) >= 6]
mo = [i for i, q in enumerate(D.get('cc', []))
      if any(a <= q[0] <= b and c <= q[1] <= e and inside(q[0], q[1], f) for a, b, c, e, f in parks)]
D['pr'], D['fn'], D['mo'] = pr, fn, mo
json.dump(D, open(OUT, 'w'), separators=(',', ':'))
import collections
print('props', len(pr), dict(sorted(collections.Counter(q[0] for q in pr).items())),
      '| fences', len(fn), dict(sorted(collections.Counter(q[0] for q in fn).items())),
      '| mossy crowns', len(mo), 'of', len(D.get('cc', [])))
