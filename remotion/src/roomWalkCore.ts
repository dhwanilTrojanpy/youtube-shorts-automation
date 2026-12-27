// RoomWalk, the part with no drawing in it: where the rooms are, where the camera is, and the checks.
// Everything here is a pure function of the props and the frame.
export type Side = 'front' | 'left' | 'right' | 'back';
export type Opening = {side: Side; at?: number; width: number; height: number; depth?: number; closed?: boolean; deep?: number; half?: number; seg?: number; bare?: boolean};
export type Line = string | {text: string; color?: string; share?: number}; // share = part of the block's width, 1 if absent
export type Word = {on: 'wall' | 'carpet' | 'door' | 'sign' | 'ceiling'; lines: Line[]; read: [number, number]; side?: Side; at?: number; y?: number; width: number; height: number; color?: string; board?: string; showAt?: number[]; hideAt?: number; plain?: boolean; min?: number; off?: number};
export type Picture = {on: 'wall' | 'doorway'; side: Side; at: number; y?: number; width: number; height: number; src?: string; label?: string; credit?: string; tint?: string; focus?: [number, number]; frame?: string; creditSize?: number; title?: string; read?: [number, number]; showAt?: number; hideAt?: number; fade?: number; draw?: 'page' | 'loading' | 'stain' | 'label'; text?: string[]; off?: number; keep?: number; swing?: [number, number][]};
export type Decor = {kind: 'boxes' | 'cone' | 'flag' | 'drip'; u: number; f: number; size?: number; turn?: number; showAt?: number; hideAt?: number; every?: number};
// a race track of tape on the carpet of one room; show = [clock, from, to] in shares of its length, straight between keys, eased
export type Strip = {room: number; pts: [number, number][]; closed?: boolean; half?: number; show: [number, number, number][]; cars?: {from: number; to: number; start: number; laps: number; color?: string}[]; line?: number};
export type RoomDef = {
  height?: number; flicker?: [number, number, number][]; // flicker: [frame, depth, spread in frames]
  id: string; left: number; right: number; length: number; light?: number; tint?: string;
  exit: {side: 'front' | 'left' | 'right'; at?: number; from?: number; width: number; height: number; drop?: {at: number; frames: number; panels?: number[]}; door?: {color: string; openAt: number; openFrames: number; hinge?: 'left' | 'right'; angle?: number}};
  keys: [number, number][]; openings?: Opening[]; words?: Word[]; pictures?: Picture[]; decor?: Decor[]; lamps?: [number, number][];
};
export type RoomWalkProps = {
  minRead?: number; durationInFrames: number; seed?: number; debug?: boolean; height?: number; supersample?: number; colors?: Record<string, string>;
  camera?: {fov?: number; height?: number; smooth?: number; turnSmooth?: number; turnLead?: number; centre?: [number, number]; pitch?: [number, number][]; dolly?: [number, number][]; dollySmooth?: number};
  mood?: {keys: [number, number][]; gain?: number; sat?: number; fog?: [number, number]; fogColor?: string}; // 0 = dim and muted, 1 = full colour
  tracks?: Strip[];
  track?: {half?: number; width?: number; gaps?: [number, number][]};
  rooms: RoomDef[];
};
export type V2 = [number, number];
export type V3 = [number, number, number];
export type Pose = {x: number; z: number; h: number}; // h = heading in radians, 0 looks along -z, + turns right

export const TH = 0.22; // wall thickness
export const W = 1080, H = 1920;
export const SAFE = {x0: 48, x1: 888, y0: 288, y1: 1500};
const RAD = Math.PI / 180;

// room space: u = right, f = forward, from the middle of the way in
export const place = (p: Pose, u: number, f: number): V2 => [p.x + u * Math.cos(p.h) + f * Math.sin(p.h), p.z + u * Math.sin(p.h) - f * Math.cos(p.h)];
const compose = (a: Pose, b: Pose): Pose => { const [x, z] = place(a, b.x, -b.z); return {x, z, h: a.h + b.h}; };
const inverse = (a: Pose): Pose => {
  const c = Math.cos(a.h), s = Math.sin(a.h);
  return {x: -(a.x * c + a.z * s), z: -(-a.x * s + a.z * c), h: -a.h};
};

// a wall seen from inside the room: `a` runs from the viewer's left to the viewer's right
export type Shape = {left: number; right: number; length: number};
export const wallLen = (r: Shape, s: Side) => (s === 'front' || s === 'back' ? r.left + r.right : r.length);
export const wallA = (r: Shape, s: Side, at: number) => (s === 'front' ? at + r.left : s === 'back' ? r.right - at : s === 'left' ? at : r.length - at);
export const wallPoint = (r: Shape, s: Side, a: number, out = 0): V2 =>
  s === 'front' ? [a - r.left, r.length + out] : s === 'back' ? [r.right - a, -out] : s === 'left' ? [-r.left - out, a] : [r.right + out, r.length - a];
export const wallDirs = (s: Side): {right: V2; normal: V2} =>
  s === 'front' ? {right: [1, 0], normal: [0, -1]} : s === 'back' ? {right: [-1, 0], normal: [0, 1]} : s === 'left' ? {right: [0, 1], normal: [1, 0]} : {right: [0, -1], normal: [-1, 0]};

export type Built = Shape & {top: number; pose: Pose; def?: RoomDef; index: number; light: number; tint?: string; cuts: Opening[]; lamps: V2[]};
type Rect = {x0: number; x1: number; z0: number; z1: number; id: string};
const rectOf = (r: Shape & {pose: Pose}, id: string): Rect => {
  const c = [place(r.pose, -r.left, 0), place(r.pose, r.right, r.length)];
  return {x0: Math.min(c[0][0], c[1][0]), x1: Math.max(c[0][0], c[1][0]), z0: Math.min(c[0][1], c[1][1]), z1: Math.max(c[0][1], c[1][1]), id};
};
const hit = (a: Rect, b: Rect) => a.x0 < b.x1 + 0.1 && b.x0 < a.x1 + 0.1 && a.z0 < b.z1 + 0.1 && b.z0 < a.z1 + 0.1;
const lampsFor = (r: Shape): V2[] => {
  const n = Math.max(1, Math.round(r.length / 2.1)), out: V2[] = [];
  for (let i = 0; i < n; i++) out.push([((r.right - r.left) / 2), ((i + 0.5) * r.length) / n]);
  return out;
};

export const layout = (p: RoomWalkProps) => {
  const D = p.durationInFrames;
  const main: Built[] = [];
  const starts: number[] = [];
  const pts: {s: number; p: V2}[] = [];
  let pose: Pose = {x: 0, z: 0, h: 0}, S = 0;
  p.rooms.forEach((r, i) => {
    const e = r.exit, at = e.at ?? 0, top = r.height ?? p.height ?? 2.9;
    const prev = p.rooms[(i + p.rooms.length - 1) % p.rooms.length].exit;
    main.push({
      top,
      left: r.left, right: r.right, length: r.length, pose, def: r, index: i, light: r.light ?? 1, tint: r.tint, lamps: r.lamps || lampsFor(r),
      cuts: [
        {side: 'back', at: 0, width: prev.width, height: prev.height, depth: 0, bare: !!prev.drop},
        {side: e.side, at, width: e.width, height: e.height, bare: !!e.drop},
        ...(r.openings || []),
        ...(r.pictures || []).filter((q) => q.on === 'doorway').map((q) => ({side: q.side, at: q.at, width: q.width, height: q.height, depth: 0.12, closed: true})),
      ],
    });
    starts.push(S);
    pts.push({s: S, p: place(pose, 0, 0)});
    if (e.side === 'front') {
      const from = e.from ?? 0, to = r.length - 0.3;
      if (at) { pts.push({s: S + from, p: place(pose, 0, from)}); S += from + Math.hypot(at, to - from); pts.push({s: S, p: place(pose, at, to)}); S += 0.3 + TH; } else S += r.length + TH;
      const [x, z] = place(pose, at, r.length + TH);
      pose = {x, z, h: pose.h};
    } else {
      const sg = e.side === 'right' ? 1 : -1, reach = (sg > 0 ? r.right : r.left) + TH;
      pts.push({s: S + at, p: place(pose, 0, at)});
      S += at + reach;
      const [x, z] = place(pose, sg * reach, at);
      pose = {x, z, h: pose.h + (sg * Math.PI) / 2};
    }
  });
  const T = pose, total = S;
  pts.push({s: S, p: [T.x, T.z]});
  const powers: Record<number, Pose> = {0: {x: 0, z: 0, h: 0}, 1: T, 2: compose(T, T), [-1]: inverse(T)};
  powers[-2] = compose(powers[-1], powers[-1]);
  // small rooms behind the side openings, as deep as there is space for
  const rects: Rect[] = [];
  const addRects = (r: Shape & {pose: Pose}, id: string) => [-1, 0, 1].forEach((k) => rects.push(rectOf({...r, pose: compose(powers[k], r.pose)}, `${id}${k ? ` (copy ${k})` : ''}`)));
  main.forEach((r) => {
    const mine = rectOf(r, r.def!.id), bad = rects.find((q) => hit(mine, q));
    if (bad) throw new Error(`RoomWalk: room "${r.def!.id}" runs into room "${bad.id}". Change a length, a width or a turn.`);
    addRects(r, r.def!.id);
  });
  const extra: Built[] = [];
  const spill = (host: Built, o: Opening, depth: number) => {
    const c = wallPoint(host, o.side, wallA(host, o.side, o.at || 0), TH), dirs = wallDirs(o.side);
    const [x, z] = place(host.pose, c[0], c[1]);
    const turn = Math.atan2(-dirs.normal[0], -dirs.normal[1]);
    const ps: Pose = {x, z, h: host.pose.h + turn};
    if (o.deep) { // a straight run of small rooms, one doorway behind the other
      const half = o.half ?? 0.8, seg = o.seg ?? 2.7;
      for (let i = 0; i < o.deep; i++) {
        const [px, pz] = place(ps, 0, i * (seg + TH)), sh = {left: half, right: half, length: seg, pose: {x: px, z: pz, h: ps.h}}, clash = rects.find((q) => q.id !== 'run' && hit(rectOf(sh, ''), q) && !(i === 0 && q.id === host.def?.id));
        if (clash) throw new Error(`RoomWalk: the long corridor of "${host.def?.id}" runs into "${clash.id}" after ${i} rooms.`);
        addRects(sh, 'run');
        extra.push({...sh, top: host.top, index: 100 + extra.length, light: host.light * (i % 3 === 1 ? 0.78 : 0.95), tint: host.tint, lamps: [[0, seg / 2]], cuts: [{side: 'back', at: 0, width: o.width, height: o.height, depth: 0}, ...(i < o.deep - 1 ? [{side: 'front' as Side, at: 0, width: o.width, height: o.height}] : [])]});
      }
      return true;
    }
    for (const [w, l] of [[1.7, 3.8], [1.4, 3], [1.1, 2.4], [0.9, 1.8], [0.8, 1.2]] as V2[]) {
      const half = Math.max(w, o.width / 2 + 0.12);
      const sh = {left: half, right: half * 0.92, length: l, pose: ps};
      if (rects.some((q) => hit(rectOf(sh, ''), q))) continue;
      addRects(sh, 'side room');
      const b: Built = {...sh, top: host.top, index: 100 + extra.length, light: host.light * (0.9 + 0.12 * ((extra.length * 7) % 3) / 2), tint: host.tint, lamps: [[0, l / 2]], cuts: [{side: 'back', at: 0, width: o.width, height: o.height, depth: 0}]};
      extra.push(b);
      if (depth < 2 && l > 2) {
        const o2: Opening = {side: 'front', at: 0.1, width: 1.1, height: 2.2};
        if (spill(b, o2, depth + 1)) b.cuts.push(o2);
      }
      return true;
    }
    return false;
  };
  main.forEach((r) => (r.def!.openings || []).forEach((o) => { if (!o.closed && !spill(r, o, 1)) throw new Error(`RoomWalk: no space behind the ${o.side} opening of room "${r.def!.id}".`); }));
  // frame -> metres along the route
  const keys: V2[] = [];
  p.rooms.forEach((r, i) => r.keys.forEach(([f, s]) => keys.push([f, starts[i] + s])));
  for (let i = 1; i < keys.length; i++) if (keys[i][0] <= keys[i - 1][0] || keys[i][1] < keys[i - 1][1]) throw new Error(`RoomWalk: route key ${i} (frame ${keys[i][0]}) goes back in time or in distance.`);
  if (keys[0][0] !== 0 || keys[keys.length - 1][0] >= D) throw new Error('RoomWalk: the first route key must be frame 0 and the last one before the end.');
  return {D, main, extra, starts, pts, total, T, powers, keys};
};
export type Layout = ReturnType<typeof layout>;

const lerpKeys = (keys: V2[], x: number) => {
  let i = 0;
  while (i < keys.length - 2 && x > keys[i + 1][0]) i++;
  const [a, b] = [keys[i], keys[i + 1]];
  return a[1] + ((b[1] - a[1]) * (x - a[0])) / (b[0] - a[0]);
};
export const distAt = (L: Layout, t: number) => {
  const k = Math.floor(t / L.D), x = t - k * L.D;
  return k * L.total + lerpKeys([...L.keys, [L.D, L.keys[0][1] + L.total]], x);
};
const routeAt = (L: Layout, S: number): Pose => {
  const k = Math.floor(S / L.total), s = S - k * L.total;
  let i = 0;
  while (i < L.pts.length - 2 && s >= L.pts[i + 1].s) i++;
  const a = L.pts[i], b = L.pts[i + 1], q = (s - a.s) / (b.s - a.s);
  // heading: the room we are in, plus the turn after its corner
  let r = 0;
  while (r < L.starts.length - 1 && s >= L.starts[r + 1]) r++;
  const room = L.main[r], e = room.def!.exit;
  const h = room.pose.h + (e.side !== 'front' && s - L.starts[r] >= e.at! ? (e.side === 'right' ? Math.PI / 2 : -Math.PI / 2) : 0);
  return compose(L.powers[k], {x: a.p[0] + (b.p[0] - a.p[0]) * q, z: a.p[1] + (b.p[1] - a.p[1]) * q, h});
};
const smooth = (sigma: number, fn: (dt: number) => number[]) => {
  const n = Math.ceil(sigma * 3.2);
  let out: number[] = [], sum = 0;
  for (let j = -n; j <= n; j++) {
    const w = Math.exp((-j * j) / (2 * sigma * sigma)), v = fn(j);
    sum += w;
    v.forEach((x, i) => { out[i] = (out[i] || 0) + x * w; });
  }
  return out.map((x) => x / sum);
};
export type Cam = {x: number; y: number; z: number; h: number; pitch: number};
export const cameraAt = (p: RoomWalkProps, L: Layout, t: number): Cam => {
  const c = p.camera || {};
  const [x, z] = smooth(c.smooth ?? 9, (j) => { const r = routeAt(L, distAt(L, t + j)); return [r.x, r.z]; });
  const lead = c.turnLead ?? 6;
  const [h] = smooth(c.turnSmooth ?? 10, (j) => [routeAt(L, distAt(L, t + lead + j)).h]);
  // dolly: extra metres straight ahead in the first room, on top of the route; may go back. Needs heading 0 at the join
  let push = 0;
  if (c.dolly) { const dk = c.dolly; [push] = smooth(c.dollySmooth ?? 4, (j) => { const q = (((t + j) % L.D) + L.D) % L.D; return [lerpKeys([...dk, [dk[0][0] + L.D, dk[0][1]]], q)]; }); }
  const pk = c.pitch && c.pitch.length ? c.pitch : ([[0, 0]] as V2[]);
  const ring: V2[] = [[pk[pk.length - 1][0] - L.D, pk[pk.length - 1][1]], ...pk, [pk[0][0] + L.D, pk[0][1]]];
  const [pitch] = smooth(7, (j) => { const q = (((t + j) % L.D) + L.D) % L.D; return [lerpKeys(ring, q)]; });
  return {x, y: c.height ?? 1.55, z: z - push, h, pitch: pitch * RAD};
};
export const doorAngle = (r: RoomDef, clock: number) => {
  const d = r.exit.door;
  if (!d) return 0;
  const q = Math.min(1, Math.max(0, (clock - d.openAt) / d.openFrames));
  const e = q * q * q * (q * (q * 6 - 15) + 10);
  return e * (d.angle ?? 100) * RAD;
};

export const project = (p: RoomWalkProps, c: Cam, v: V3): [number, number, number] => {
  const dx = v[0] - c.x, dy = v[1] - c.y, dz = v[2] - c.z;
  const r = dx * Math.cos(c.h) + dz * Math.sin(c.h), f0 = dx * Math.sin(c.h) - dz * Math.cos(c.h);
  const f = f0 * Math.cos(c.pitch) + dy * Math.sin(c.pitch), up = -f0 * Math.sin(c.pitch) + dy * Math.cos(c.pitch);
  const k = H / 2 / Math.tan(((p.camera?.fov ?? 70) * RAD) / 2), [cx, cy] = p.camera?.centre ?? [468, 894];
  return [cx + (k * r) / f, cy - (k * up) / f, f];
};
export const roomHeight = (p: RoomWalkProps) => p.height ?? 2.9;
// the four corners of a word in room space (u, y, f): top left, top right, bottom left, bottom right
export const wordCorners = (p: RoomWalkProps, r: RoomDef, w: Word): V3[] => {
  const a = w.width / 2, b = w.height / 2;
  if (w.on === 'carpet' || w.on === 'ceiling') {
    const y = w.on === 'carpet' ? 0 : r.height ?? roomHeight(p), s = w.on === 'carpet' ? 1 : -1, f = w.at ?? r.length / 2;
    return [[-a, y, f + s * b], [a, y, f + s * b], [-a, y, f - s * b], [a, y, f - s * b]];
  }
  const y = w.y ?? 1.5;
  let c: V2, dir: V2;
  if (w.on === 'wall') { const s = w.side || 'front'; c = wallPoint(r, s, wallA(r, s, w.at ?? 0)); dir = wallDirs(s).right; }
  else if (w.on === 'door') { c = [r.exit.at ?? 0, r.length]; dir = [1, 0]; }
  else { c = [0, w.at ?? r.length / 2]; dir = [1, 0]; }
  return ([[-a, b], [a, b], [-a, -b], [a, -b]] as V2[]).map(([i, j]) => [c[0] + dir[0] * i, y + j, c[1] + dir[1] * i]);
};
export const wordBox = (p: RoomWalkProps, L: Layout, room: number, w: Word, t: number) => {
  const c = cameraAt(p, L, t), q = wordCorners(p, p.rooms[room], w).map(([u, y, f]) => { const [x, z] = place(L.main[room].pose, u, f); return project(p, c, [x, y, z]); });
  const xs = q.map((v) => v[0]), ys = q.map((v) => v[1]);
  return {x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys), near: Math.min(...q.map((v) => v[2])), skew: Math.abs(q[0][1] - q[1][1]) / Math.max(1, Math.abs(q[1][0] - q[0][0]))};
};
const segDist = (p: V2, a: V2, b: V2) => {
  const d: V2 = [b[0] - a[0], b[1] - a[1]], l = d[0] * d[0] + d[1] * d[1];
  const q = Math.min(1, Math.max(0, ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / l));
  return Math.hypot(p[0] - a[0] - q * d[0], p[1] - a[1] - q * d[1]);
};
export const clearance = (p: RoomWalkProps, L: Layout, t: number) => {
  const c = cameraAt(p, L, t), at: V2 = [c.x, c.z];
  let best = 99;
  ([0, 1] as const).forEach((k) => L.main.forEach((r) => {
    const ps = compose(L.powers[k], r.pose), P = (v: V2) => place(ps, v[0], v[1]);
    (['front', 'left', 'right', 'back'] as Side[]).forEach((s) => {
      const dr = r.def!.exit.drop;
      const holes = r.cuts.filter((o) => o.side === s && !o.closed && !(o.bare && s === 'front' && dr && t - k * L.D < dr.at + dr.frames * 0.9)).map((o) => { const a = wallA(r, s, o.at || 0); return [a - o.width / 2, a + o.width / 2] as V2; }).sort((a, b) => a[0] - b[0]);
      let from = 0;
      [...holes, [wallLen(r, s), 99] as V2].forEach(([a, b]) => { if (a > from + 0.01) best = Math.min(best, segDist(at, P(wallPoint(r, s, from)), P(wallPoint(r, s, a)))); from = b; });
    });
    const d = r.def!.exit.door;
    if (d) {
      const g = d.hinge === 'left' ? -1 : 1, w = r.def!.exit.width, an = doorAngle(r.def!, t - k * L.D), hu = (r.def!.exit.at ?? 0) + (g * w) / 2;
      best = Math.min(best, segDist(at, P([hu, r.length + TH]), P([hu - g * w * Math.cos(an), r.length + TH + w * Math.sin(an)])));
    }
  }));
  return best;
};
export const checkRoomWalk = (p: RoomWalkProps) => {
  const L = layout(p), bad: string[] = [];
  for (let t = 0; t < L.D; t += 1) { const c = clearance(p, L, t); if (c < 0.4) bad.push(`frame ${t}: the camera is ${c.toFixed(2)} m from a wall or a door`); }
  p.rooms.forEach((r, i) => (r.words || []).forEach((w) => {
    const name = w.lines.map((l) => (typeof l === 'string' ? l : l.text)).join(' ');
    if (w.showAt && (w.showAt.length !== w.lines.length || Math.max(...w.showAt) + 4 > w.read[0])) bad.push(`"${name}": showAt needs one frame per line, all up before the read starts`);
    if (w.hideAt !== undefined && w.hideAt < w.read[1]) bad.push(`"${name}" goes before its read ends`);
    if (w.read[1] - w.read[0] < 29 || (p.minRead && w.read[1] - w.read[0] < (w.min ?? p.minRead))) bad.push(`"${name}" has too little time to be read`);
    for (const t of [w.read[0], (w.read[0] + w.read[1]) / 2, w.read[1]]) {
      const b = wordBox(p, L, i, w, t);
      if (b.near < 0.1 || b.x0 < SAFE.x0 || b.x1 > SAFE.x1 || b.y0 < SAFE.y0 || b.y1 > SAFE.y1) bad.push(`"${name}" leaves the safe area at frame ${t}: x ${b.x0.toFixed(0)}-${b.x1.toFixed(0)}, y ${b.y0.toFixed(0)}-${b.y1.toFixed(0)}`);
      if ((0.7 * (b.y1 - b.y0)) / w.lines.length < 44) bad.push(`"${name}" is under 44 px at frame ${t}`);
    }
  }));
  p.rooms.forEach((r, i) => (r.pictures || []).forEach((q) => {
    if (!q.read) return;
    for (const t of [q.read[0], (q.read[0] + q.read[1]) / 2, q.read[1]]) {
      const b = wordBox(p, L, i, {on: 'wall', side: q.side, at: q.at, y: q.y ?? 1.55, width: q.width, height: q.height, lines: [], read: q.read}, t), px = ((q.creditSize ?? 0.08) * (b.y1 - b.y0)) / q.height;
      if (b.near < 0.1 || b.x0 < 0 || b.x1 > 1000 || b.y0 < SAFE.y0 || b.y1 > SAFE.y1 || px < 24) bad.push(`picture "${q.credit}" at frame ${t}: x ${b.x0.toFixed(0)}-${b.x1.toFixed(0)}, y ${b.y0.toFixed(0)}-${b.y1.toFixed(0)}, credit ${px.toFixed(0)} px`);
    }
    if (q.read[1] - q.read[0] < 45) bad.push(`picture "${q.credit}" is readable for under 1.5 s`);
  }));
  if (bad.length && !p.debug) throw new Error(`RoomWalk props:\n- ${bad.slice(0, 14).join('\n- ')}`);
  return bad;
};

const ease = (q: number) => q * q * (3 - 2 * q);
export const moodAt = (p: RoomWalkProps, t: number) => {
  const m = p.mood;
  if (!m) return 1;
  const D = p.durationInFrames, x = ((t % D) + D) % D, k = m.keys;
  if (x <= k[0][0]) return k[0][1];
  for (let i = 1; i < k.length; i++) if (x <= k[i][0]) return k[i - 1][1] + (k[i][1] - k[i - 1][1]) * ease((x - k[i - 1][0]) / (k[i][0] - k[i - 1][0]));
  return k[k.length - 1][1];
};
export const flickerAt = (r: RoomDef | undefined, D: number, t: number) => {
  let v = 1;
  for (const [f, depth, spread] of r?.flicker || []) for (const k of [-1, 0, 1]) v -= depth * Math.exp(-(((((t % D) + D) % D) - f - k * D) ** 2) / (2 * spread * spread));
  return v;
};
export const stripAt = (s: Strip, clock: number): V2 => {
  const k = s.show;
  if (clock <= k[0][0]) return [k[0][1], k[0][2]];
  for (let i = 1; i < k.length; i++) if (clock <= k[i][0]) { const q = ease((clock - k[i - 1][0]) / (k[i][0] - k[i - 1][0])); return [k[i - 1][1] + (k[i][1] - k[i - 1][1]) * q, k[i - 1][2] + (k[i][2] - k[i - 1][2]) * q]; }
  return [k[k.length - 1][1], k[k.length - 1][2]];
};
