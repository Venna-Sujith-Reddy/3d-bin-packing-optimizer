// Extreme point first fit decreasing, a line by line port of binpack3d/heuristics.py
// so the browser demo runs the same algorithm as the Python package.
// tests/test_js_parity.py checks that both give identical placements.

const SORT_KEYS = {
  volume: (it) => [it.l * it.w * it.h, Math.max(it.l, it.w, it.h)],
  height: (it) => [it.h, it.l * it.w * it.h],
  area: (it) => [it.l * it.w, it.h],
  max_side: (it) => [Math.max(it.l, it.w, it.h), it.l * it.w * it.h],
};

function orientations(it, allowRotation) {
  if (!allowRotation) return [[it.l, it.w, it.h]];
  const [a, b, c] = [it.l, it.w, it.h];
  const perms = [[a, b, c], [a, c, b], [b, a, c], [b, c, a], [c, a, b], [c, b, a]];
  const out = [];
  for (const p of perms) if (!out.some((q) => q[0] === p[0] && q[1] === p[1] && q[2] === p[2])) out.push(p);
  return out;
}

function overlaps(a, b) {
  return a.x < b.x + b.dx && b.x < a.x + a.dx &&
         a.y < b.y + b.dy && b.y < a.y + a.dy &&
         a.z < b.z + b.dz && b.z < a.z + a.dz;
}

function supportRatio(p, others) {
  if (p.z === 0) return 1;
  let s = 0;
  for (const o of others) {
    if (o.z + o.dz !== p.z) continue;
    const ox = Math.min(p.x + p.dx, o.x + o.dx) - Math.max(p.x, o.x);
    const oy = Math.min(p.y + p.dy, o.y + o.dy) - Math.max(p.y, o.y);
    s += Math.max(ox, 0) * Math.max(oy, 0);
  }
  return s / (p.dx * p.dy);
}

function project(pt, axis, placed) {
  let best = 0;
  for (const q of placed) {
    const lo = [q.x, q.y, q.z], size = [q.dx, q.dy, q.dz];
    const far = lo[axis] + size[axis];
    if (far > pt[axis]) continue;
    let inside = true;
    for (let a = 0; a < 3; a++) {
      if (a === axis) continue;
      if (!(lo[a] <= pt[a] && pt[a] < lo[a] + size[a])) { inside = false; break; }
    }
    if (inside && far > best) best = far;
  }
  const out = pt.slice();
  out[axis] = best;
  return out;
}

function insideAny(pt, placed) {
  const [x, y, z] = pt;
  return placed.some((q) => q.x <= x && x < q.x + q.dx && q.y <= y && y < q.y + q.dy && q.z <= z && z < q.z + q.dz);
}

function tryBin(item, bin, box, allowRotation, minSupport) {
  const pts = [...bin.points.values()].sort((p, q) => p[2] - q[2] || p[1] - q[1] || p[0] - q[0]);
  for (const [x, y, z] of pts) {
    for (const [dx, dy, dz] of orientations(item, allowRotation)) {
      if (x + dx > box.L || y + dy > box.W || z + dz > box.H) continue;
      const c = { item_id: item.id, bin: bin.index, x, y, z, dx, dy, dz };
      if (bin.placements.some((q) => overlaps(c, q))) continue;
      if (minSupport > 0 && supportRatio(c, bin.placements) + 1e-9 < minSupport) continue;
      return c;
    }
  }
  return null;
}

function cmpDesc(ka, kb) {
  for (let i = 0; i < ka.length; i++) if (ka[i] !== kb[i]) return kb[i] - ka[i];
  return 0;
}

export function extremePointFFD(items, box, sort = "volume", allowRotation = true, minSupport = 0) {
  const key = SORT_KEYS[sort];
  const order = items.slice().sort((a, b) => cmpDesc(key(a), key(b)) || a.id - b.id);
  const bins = [];
  for (const it of order) {
    if (!orientations(it, allowRotation).some((o) => o[0] <= box.L && o[1] <= box.W && o[2] <= box.H)) {
      throw new Error(`item ${it.id} does not fit in the bin`);
    }
    let placed = null;
    for (const b of bins) { placed = tryBin(it, b, box, allowRotation, minSupport); if (placed) break; }
    if (!placed) {
      const b = { index: bins.length, placements: [], points: new Map([["0,0,0", [0, 0, 0]]]) };
      bins.push(b);
      placed = tryBin(it, b, box, allowRotation, minSupport);
    }
    const b = bins[placed.bin];
    b.placements.push(placed);
    const p = placed;
    const corners = [[[p.x + p.dx, p.y, p.z], [1, 2]], [[p.x, p.y + p.dy, p.z], [0, 2]], [[p.x, p.y, p.z + p.dz], [0, 1]]];
    for (const [corner, axes] of corners) {
      b.points.set(corner.join(), corner);
      for (const ax of axes) { const q = project(corner, ax, b.placements); b.points.set(q.join(), q); }
    }
    for (const [k, pt] of [...b.points]) if (insideAny(pt, b.placements)) b.points.delete(k);
  }
  return { placements: bins.flatMap((b) => b.placements), n_bins: bins.length, method: `ep-ffd/${sort}` };
}

export function bestHeuristic(items, box, allowRotation = true, minSupport = 0) {
  let best = null;
  for (const s of Object.keys(SORT_KEYS)) {
    const r = extremePointFFD(items, box, s, allowRotation, minSupport);
    if (!best || r.n_bins < best.n_bins) best = r;
  }
  return best;
}

export function lowerBound(items, box) {
  const V = box.L * box.W * box.H;
  const vol = items.reduce((s, it) => s + it.l * it.w * it.h, 0);
  const l0 = Math.ceil(vol / V);
  const big = items.filter((it) => it.l * it.w * it.h > V / 2);
  const smallVol = vol - big.reduce((s, it) => s + it.l * it.w * it.h, 0);
  const leftover = big.reduce((s, it) => s + V - it.l * it.w * it.h, 0);
  const l1 = big.length + Math.ceil(Math.max(0, smallVol - leftover) / V);
  return Math.max(l0, l1, items.length ? 1 : 0);
}
