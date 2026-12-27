// THE FOLD, by torchlight: a real typed letter lies folded in thirds on a dark desk. It opens top third, bottom third, then sideways,
// while a hand-held torch picks out lines. Two endings: the light narrows to a point and the letter folds back to frame 0 (refold), or the camera
// pushes into the opening picture on the last sheet and runs straight on into frame 0 (loop).
// 1080 x 1920, 30 fps. Guide: docs/FOLD_ENGINE.md.
//
// COORDINATES
//   page px  : the page is 940 wide and 940 / aspect high (1231 for the default letter scan), (0,0) = its top left corner when open.
//              TH = a third of the height (410). The closed letter covers the middle third, y 410-820. The torch keys use page px.
//              Page open: screen x = page x + 20, screen y = page y + 190 (a few px of drift). Read area: page x 28-868, y 98-1058.
//              Closed:    screen x = 514 + 1.06 (x - 470), screen y = 700 + 1.06 (y - 615).
//   panel px : the reverse of a flap, seen upright: 940 x 410 (470 wide in 'half' mode). Reverse of the leaf: 940 (470) x full height.
//
// ADDED 2026-12-26 (all optional, old props look the same): torch.desk = brightness of the bare desk (1); prints[].lit = how far a loose print escapes the dark, as insets[].lit
//
// PROPS (* = needed)
//   durationInFrames*  with a refold it must equal refold.at + refold.frames
//   seed, fonts, brand, audio (music may fall to 0), debug: as FoldStrip
//   page*              {src*, aspect=0.7637 (w / h), insets?, lines?, sources?, horizon?}: the scan, shown as itself
//   under              the same shape: the sheet behind it ('leaf' mode only), for instance page 2 of the memo
//   reverse            {top?, bottom?, leaf?}: {insets?, lines?, sources?} printed on the reverse faces. `top` is what frame 0 shows
//     insets[]         {x, y, w, h, media (as FoldStrip), at? (develops then; default: there from the start), lit=0.7, lines?[]}
//                       lit = how far the picture escapes the dark: 0 = seen only in the beam, 1 = never dark. Its own lines share that light
//     lines[]          as FoldStrip lines. On paper they default to ink, inside an inset to off-white
//     sources[]        {text, x, y, at=0, size=24}: a typed slip laid on the sheet, never part of the document
//     horizon          {crease: 'upper' | 'lower', media (image), aspect* (w / h of the picture), horizonY* (0-1: where the horizon is),
//                       zoom=1, x=0.5, h? (default: down to the foot of the sheet), at?, lit=0.55, lines?[]}: ground only, its horizon ON the crease
//   folds*             {top: {at*, frames=34}, bottom: {at*, frames=34}, side: {at*, frames=44, mode: 'leaf' | 'half'}}
//                       leaf = the first sheet turns over to the left and shows `under`.
//                       half = the page was first folded in half: it opens to the right, and only then can the page be read
//   torch*             {keys*: [{frame, x, y, r, zoom=1}] (page px; zoom > 1 = lean in on the lit words, which move to screen x 468, y 740), dark=0.965, sway=1, haze=1, point=56, spin=-24}: the first key must be at frame 0
//   prints             [{src, x, y, w, h, rotate}]: loose photos on the desk (page px), under the letter
//   grain=0.5, grade='grayscale(1) contrast(1.06)' (for all media without a grade of their own)
//   camera             {tilt=5, drift=4, keys?: [{frame, x, y, scale}]}: keys put that page point at screen (490, 768)
//   refold             {at, frames=78}: the letter shuts again. Give either refold or loop
//   lines and sources on any sheet or inset may also have `until`: gone at that frame (fades over 6 frames)
//   loop               {fill, pullBack=36, pushIn=40, hold=6, push=0}: hold = frames the opening picture stays full; push = extra slow zoom during the hold (0.06 = 6 %).
//                       no shutting. The last frame runs straight into frame 0
//     fill*            {x, y, w, h, media, lines?, focus=[0.5, 0.5], zoomRate=0.024, lit=0.7, last?}: THE OPENING PICTURE, in panel px of reverse.top (the closed
//                       letter: 940 x 410, 'half' mode 470 x 410). Describe it here only; the engine also draws it on the last sheet (`under`; `page` in 'half' mode).
//                       Its 9:16 part (placed by focus: across, down) fills the frame at frame 0 and at the end. That part is at most 224 x 398 px, so it is enlarged
//                       4.8 times or more: use a picture at least 3500 px wide for a full-width box, and lines of 10-14 px inside that part (48-67 px on screen).
//                       Print the words for the normal view beside it, in reverse.top.lines.
//                       last {x, y, w}: where it lies on the last sheet, in page px, inside one third ('half': inside x 0-470). Default: the same place in the bottom third.
//                       lines with at 0 are there at both ends; a line with at 10 or later is seen only after the opening. zoomRate replaces media.zoom.
//                       A clip needs trimBefore of at least (durationInFrames - folds.side.at) x playbackRate.
//     pullBack, pushIn frame at which the normal view is reached; length of the last move. The torch follows by itself: during both moves torch.keys fade out and in
//     Nothing else may lie inside the part that fills the frame, on either sheet (checked).
import React from 'react';
import {AbsoluteFill, Easing, Img, interpolate, random, staticFile, useCurrentFrame} from 'remotion';
import {Fibre, Media, PrintedLine, SafeGuide, fontOf} from './FoldStrip';
import type {FLine, FMedia, FPalette, FoldStripProps, VideoMode} from './FoldStrip';
import {MarkerMark} from './LongformBrand';
import {LOOP_HOLD, CL, FoldAudio, LoopPicture, boxesMeet, bump, cosD, endingOf, file, leadIn, leadInFault, lineBox, loopAmount, loopFaults, loopView, rnd, sinD} from './FoldParts';
import type {FoldLoop, LoopFill} from './FoldParts';

export type TLine = FLine & {until?: number};
export type TInset = {x: number; y: number; w: number; h: number; media: FMedia; at?: number; lit?: number; lines?: TLine[]};
export type THorizon = {crease?: 'upper' | 'lower'; media: FMedia; aspect: number; horizonY: number; zoom?: number; x?: number; h?: number; at?: number; lit?: number; lines?: FLine[]};
export type TSheet = {src?: string; aspect?: number; insets?: TInset[]; lines?: TLine[]; sources?: {text: string; x: number; y: number; at?: number; until?: number; size?: number}[]; horizon?: THorizon};
export type TorchLoop = Omit<FoldLoop, 'fill'> & {push?: number; fill: LoopFill & {lit?: number; last?: {x: number; y: number; w?: number}}};
export type FoldTorchProps = {
  durationInFrames: number; seed?: string; fonts?: FoldStripProps['fonts']; page: TSheet & {src: string}; under?: TSheet; reverse?: {top?: TSheet; bottom?: TSheet; leaf?: TSheet};
  folds: {top: {at: number; frames?: number}; bottom: {at: number; frames?: number}; side: {at: number; frames?: number; mode?: 'leaf' | 'half'}};
  torch: {keys: {frame: number; x: number; y: number; r: number; zoom?: number}[]; dark?: number; desk?: number; sway?: number; haze?: number; point?: number; spin?: number};
  prints?: {src: string; x: number; y: number; w: number; h: number; rotate?: number; lit?: number}[]; grain?: number; grade?: string; camera?: {tilt?: number; drift?: number; keys?: {frame: number; x: number; y: number; scale: number}[]};
  refold?: {at: number; frames?: number; fallback?: boolean}; loop?: TorchLoop; audio?: FoldStripProps['audio']; brand?: FoldStripProps['brand']; debug?: boolean;
};

const W = 940, STRIPS = 20, SHUT_T = 175.5, SHUT_B = 178.6;
const PAL: FPalette = {paper: '#DEDDD8', paperEdge: '#A9A7A0', ink: '#141414', accent: '#141414', text: '#F4F2EA'};
/** With loop the thirds are whole px (a change of 2 px at most): the browser rounds part px, and at the join a part px is enlarged 5 times. */
const heightOf = (p: FoldTorchProps) => { const h = W / (p.page.aspect || 0.7637); return p.loop ? 3 * Math.round(h / 3) : h; };
/** Where the opening picture lies on the last sheet, and how much larger it is there than on the closed letter. */
const lastPlace = (q: TorchLoop['fill'], TH: number) => { const w = q.last?.w ?? q.w, k = w / q.w; return {x: q.last?.x ?? q.x, y: q.last?.y ?? 2 * TH + q.y, w, h: q.h * k, k}; };

// ------------------------------------------------------------------------------------------------ paper movement
/** A folded flap: 1 = shut, 0 = flat. A tug, the lift, it lands on the desk, springs back up a little (paper remembers), settles. */
const flap = (f: number, at: number, frames: number, shut: number) => { const t = ((f - at) * 30) / frames;
  if (t <= 0) return shut; if (t <= 3) return interpolate(t, [0, 3], [shut, shut - 9], {...CL, easing: Easing.out(Easing.quad)});
  if (t <= 20) return interpolate(t, [3, 20], [shut - 9, 0], {...CL, easing: Easing.bezier(0.45, 0.02, 0.62, 1)});
  return t < 25.5 ? 7.5 * Math.sin((Math.PI * (t - 20)) / 5.5) : t < 30 ? 1.8 * Math.sin((Math.PI * (t - 25.5)) / 4.5) : 0; };
const reflap = (f: number, a: number, b: number, shut: number) => { const t = (f - a) / (b - a);
  return t <= 0 ? 0 : t >= 1 ? shut : t < 0.82 ? interpolate(t, [0, 0.82], [0, shut], {...CL, easing: Easing.bezier(0.5, 0, 0.6, 1)}) : shut - 5 * Math.sin((Math.PI * (t - 0.82)) / 0.18); };
/** Angle of one strip of the turning sheet (0-1 across it): the free edge leads, so the paper bends. */
const bendAt = (p: number, q: number, end: number) => end * interpolate(p * 1.42 - 0.42 * (1 - q), [0, 1], [0, 1], {...CL, easing: Easing.bezier(0.42, 0, 0.5, 1)});

// ------------------------------------------------------------------------------------------------ light
type Light = {x: number; y: number; r: number; dark: number; spin: number};
type Local = {cx: number; cy: number; sx: number; sy: number};
/** The torch on one flat face: a hot core, a dimmer plateau, a real edge, then spill into the dark. On a turning face the caller
 *  stretches it (sx, sy = 1 / cos), as light does on a slope: that is what keeps it from looking like a vignette. */
export const Beam: React.FC<{l: Light; at: Local; k?: number}> = ({l, at, k = 1}) => { const R = Math.max(1, l.r), d = (a: number) => `rgba(5,5,7,${Math.min(1, a) * k})`, S = 7000;
  const stops = ([[0, 0], [0.3, 0.02], [0.52, 0.17], [0.6, 0.2], [0.68, 0.14], [0.76, 0.24], [0.86, 0.52], [0.95, 0.78], [1.08, 0.875], [1.5, 0.93], [2.3, l.dark]] as [number, number][]).map(([p, a]) => `${d(a * (l.dark / 0.965))} ${p * R}px`).join(', ');
  return <div style={{position: 'absolute', inset: 0, overflow: 'hidden'}}>
    <div style={{position: 'absolute', left: at.cx - S / 2, top: at.cy - S / 2, width: S, height: S, transform: `scale(${at.sx}, ${at.sy}) rotate(${l.spin}deg) scale(1.13, 0.94)`, background: `radial-gradient(circle at 50% 50%, ${stops})`}} />
    <div style={{position: 'absolute', left: at.cx - S / 2, top: at.cy - S / 2, width: S, height: S, transform: `scale(${at.sx}, ${at.sy})`, background: `radial-gradient(circle at ${S / 2 + R * 0.06}px ${S / 2 + R * 0.05}px, rgba(255,252,240,${0.2 * k}), rgba(255,252,240,0) ${R * 0.5}px)`}} />
  </div>; };

/** Light and dark of a sloping face. from = the side the hinge is on. */
const Slope: React.FC<{a: number; from: 'top' | 'bottom' | 'left' | 'right'}> = ({a, from}) => { const s = Math.abs(sinD(a)); if (s < 0.004) return null; const dir = {top: 180, bottom: 0, left: 90, right: 270}[from];
  return <div style={{position: 'absolute', inset: 0, background: `linear-gradient(${dir}deg, rgba(6,6,8,${0.62 * s}), rgba(6,6,8,${0.34 * s}) 55%, rgba(6,6,8,${0.2 * s}))`}} />; };

const Crease: React.FC<{side: 'top' | 'bottom' | 'left' | 'right'; seed: string; len: number}> = ({side, seed, len}) => { const v = side === 'left' || side === 'right', near = side === 'top' || side === 'left', dir = {top: 180, bottom: 0, left: 90, right: 270}[side];
  const box: React.CSSProperties = {position: 'absolute', [side]: 0, ...(v ? {top: 0, bottom: 0, width: 34} : {left: 0, right: 0, height: 34})};
  return <><div style={{...box, background: near ? `linear-gradient(${dir}deg, rgba(255,255,255,0.7) 0 1.6px, rgba(20,20,22,0.26) 3px, rgba(20,20,22,0.07) 14px, rgba(20,20,22,0) 34px)` : `linear-gradient(${dir}deg, rgba(20,20,22,0.42) 0 1.4px, rgba(20,20,22,0.17) 4px, rgba(20,20,22,0.05) 16px, rgba(20,20,22,0) 34px)`}} />
    {v ? null : <svg width={len} height={14} style={{position: 'absolute', left: 0, [side]: 0}}>{Array.from({length: 34}, (_, k) => <path key={k} d={`M ${random(seed + k) * len} ${rnd(seed + 'y' + k, 1, 11)} l ${rnd(seed + 'l' + k, 3, 20)} ${rnd(seed + 'm' + k, -2, 2)}`} stroke={`rgba(255,255,255,${rnd(seed + 'o' + k, 0.2, 0.6)})`} strokeWidth={rnd(seed + 'w' + k, 0.6, 1.6)} />)}</svg>}</>; };

// ------------------------------------------------------------------------------------------------ one window onto a sheet
type Ctx = {f: number; lf: number; H: number; light: Light; fonts: NonNullable<FoldStripProps['fonts']>; grade: string; mode: (sheet: string, i: number) => VideoMode; since: (sheet: string, i: number) => number; RA: number; RF: number; closing: boolean; opening: string; glow: number; card?: Card};
/** The opening picture on its two sheets (loop). U = 1 when the camera is square to it and it fills the frame. */
type Card = {q: TorchLoop['fill']; first: string; last: string; at: {x: number; y: number; w: number; h: number; k: number}; D: number; lead: number; U: number};
const gone = (until: number | undefined, f: number) => (until == null ? 1 : interpolate(f, [until - 6, until], [1, 0], CL));
type Win = {x: number; y: number; w: number; h: number};
const Slice: React.FC<{c: Ctx; id: string; s?: TSheet; full: {w: number; h: number}; win: Win; beam: Local; children?: React.ReactNode; over?: React.ReactNode}> = ({c, id, s, full, win, beam, children, over}) => {
  const hits = (q: Win) => q.x < win.x + win.w && q.x + q.w > win.x && q.y < win.y + win.h && q.y + q.h > win.y, first = id === c.opening, f = first ? c.lf : c.f, TH = c.H / 3;
  const inBox = (x: number, y: number): Local => ({...beam, cx: beam.cx + win.x - x, cy: beam.cy + win.y - y});
  const z = s?.horizon, zy = z ? (z.crease === 'upper' ? TH : 2 * TH) : 0, zr: Win | null = z ? {x: 0, y: zy, w: full.w, h: z.h ?? c.H - zy} : null;
  const picture = (key: string, q: Win, at: number | undefined, lit: number, body: React.ReactNode, lines?: TLine[], cut = true) => { if (!hits(q)) return null; const o = at == null || at <= 0 ? 1 : interpolate(f, [at, at + 12], [0, 1], CL); if (o <= 0) return null;
    return <div key={key} style={{position: 'absolute', left: q.x, top: q.y, width: q.w, height: q.h, overflow: 'hidden', background: '#0b0b0c', opacity: o}}>{body}
      {cut ? <div style={{position: 'absolute', inset: 0, boxShadow: 'inset 0 7px 15px 1px rgba(0,0,0,0.6), inset 0 0 0 1.5px rgba(0,0,0,0.55)'}} /> : null}
      <div style={{position: 'absolute', left: -q.x, top: -q.y, width: full.w, height: full.h}}>{[true, false].map((sh) => (lines || []).map((l, i) => <div key={i + String(sh)} style={{opacity: gone(l.until, f)}}><PrintedLine l={{font: 'type', ...l}} f={f} pal={PAL} fonts={c.fonts} shadeOnly={sh} /></div>))}</div>
      <Beam l={c.light} at={inBox(q.x, q.y)} k={1 - lit * c.glow} /></div>; };
  return <div style={{position: 'absolute', left: 0, top: 0, width: win.w, height: win.h, overflow: 'hidden', background: PAL.paper}}>
    <div style={{position: 'absolute', left: -win.x, top: -win.y, width: full.w, height: full.h}}>
      {s?.src ? <Img src={file(s.src)} style={{position: 'absolute', left: 0, top: 0, width: full.w, height: full.h, filter: 'grayscale(1) brightness(0.8) contrast(1.75) brightness(0.96)'}} /> : null}
      <Fibre o={0.75} />
      {(s?.lines || []).map((l, i) => <div key={i} style={{opacity: gone(l.until, f)}}><PrintedLine l={{font: 'type', colour: PAL.ink, ...l}} f={f} pal={PAL} fonts={c.fonts} /></div>)}
    </div>
    {over}
    <Beam l={c.light} at={beam} />
    <div style={{position: 'absolute', left: -win.x, top: -win.y, width: full.w, height: full.h}}>
      {(s?.insets || []).map((n, i) => { const start = c.since(id, i), back = first && c.closing;
        return picture('i' + i, n, n.at, n.lit ?? 0.7, <Media m={{grade: c.grade, ...(back ? leadIn(n.media, c.RF) : n.media)}} clock={back ? c.lf : c.f - start} len={150} mode={c.mode(id, i)} holdClock={Math.max(0, c.RA - start)} startFrame={back ? c.RA : start} />, n.lines); })}
      {z && zr ? picture('hz', zr, z.at, z.lit ?? 0.55, (() => { const w = full.w * (z.zoom || 1), h = w / z.aspect; return <><Img src={file(z.media.src)} style={{position: 'absolute', left: -(w - full.w) * (z.x ?? 0.5), top: -z.horizonY * h, width: w, height: h, filter: z.media.grade || c.grade}} />
        <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 16, background: 'linear-gradient(180deg, rgba(255,255,255,0.75) 0 1.5px, rgba(255,255,255,0.12) 5px, rgba(255,255,255,0))'}} /></>; })(), z.lines, false) : null}
      {(s?.sources || []).map((q, i) => { const at = q.at || 0, size = q.size || 24, y = q.y - size, w = 24 + q.text.length * size * 0.56; if (f < at || (q.until != null && f >= q.until) || !hits({x: q.x, y, w, h: size * 1.7})) return null; const n = at <= 0 ? 999 : Math.floor((f - at) * 1.6);
        return <div key={'s' + i} style={{position: 'absolute', left: q.x, top: y, height: size * 1.6, padding: '0 14px', opacity: gone(q.until, f), overflow: 'hidden', whiteSpace: 'pre', background: '#c9c6bb', color: '#161616', fontSize: size, lineHeight: `${size * 1.78}px`, clipPath: 'polygon(0 3%, 99.3% 0, 100% 40%, 99.2% 97%, 0.4% 100%)', ...fontOf('type')}}>{q.text.slice(0, n)}<Beam l={c.light} at={inBox(q.x, y)} k={1 - 0.7 * c.glow} /></div>; })}
      {c.card && (id === c.card.first || id === c.card.last) ? (() => { const d = c.card!, head = id === d.first, k = head ? 1 : d.at.k, b = head ? {x: d.q.x, y: d.q.y, w: d.q.w, h: d.q.h} : d.at; if (!hits(b)) return null; const o = inBox(b.x, b.y), edge = 1 - d.U;
        return <div style={{position: 'absolute', left: b.x, top: b.y, width: d.q.w, height: d.q.h, transformOrigin: '0 0', transform: k === 1 ? undefined : `scale(${k})`}}><LoopPicture q={{...d.q, media: {grade: c.grade, ...d.q.media}}} lf={head ? c.f : c.f - d.D} lead={d.lead} start={head ? 0 : d.D - d.lead} pal={PAL} fonts={c.fonts} font="type">
          <div style={{position: 'absolute', inset: 0, boxShadow: `inset 0 7px 15px 1px rgba(0,0,0,${0.6 * edge}), inset 0 0 0 1.5px rgba(0,0,0,${0.55 * edge})`}} />
          <Beam l={{...c.light, r: c.light.r / k}} at={{...o, cx: o.cx / k, cy: o.cy / k}} k={1 - (d.q.lit ?? 0.7) * (c.glow + (1 - c.glow) * d.U)} /></LoopPicture></div>; })() : null}
    </div>
    {children}
  </div>; };

// ------------------------------------------------------------------------------------------------ checks
/** Stops a render early when the props cannot work. Called from calculateMetadata in Root.tsx. */
export const checkFoldTorch = (p: FoldTorchProps) => { const bad: string[] = [], {top: T, bottom: B, side: S} = p.folds || ({} as FoldTorchProps['folds']), r = endingOf(p), rf = r?.frames ?? 78, mode = S?.mode || 'leaf';
  if (!p.page?.src) bad.push('page.src is missing');
  if (!T || !B || !S) bad.push('folds needs top, bottom and side');
  else { const t1 = T.at + (T.frames || 34), b1 = B.at + (B.frames || 34), s1 = S.at + (S.frames || 44);
    if (B.at < t1) bad.push(`the bottom third opens at ${B.at}, before the top third has settled (frame ${t1})`);
    if (S.at < b1) bad.push(`the side fold opens at ${S.at}, before the bottom third has settled (frame ${b1})`);
    if (r && r.at < s1) bad.push(`refold starts before the side fold has settled (frame ${s1})`); }
  if (!r) { if (!p.loop) bad.push('an ending is missing: give refold or loop'); } else { if (r.at + rf !== p.durationInFrames) bad.push(`refold.at + refold.frames is ${r.at + rf}, but durationInFrames is ${p.durationInFrames}`); if (rf < 60) bad.push(`refold.frames is ${rf}; three folds need 60 or more`); }
  const K = p.torch?.keys || []; if (!K.length || K[0].frame !== 0) bad.push('torch.keys must start with a key at frame 0');
  K.forEach((k, i) => { if (i && k.frame <= K[i - 1].frame) bad.push(`torch.keys: frame ${k.frame} does not come after ${K[i - 1].frame}`); if (r && k.frame > r.at) bad.push(`torch.keys: frame ${k.frame} lies inside the refold, where the light moves by itself`); });
  if (mode === 'leaf' && !p.under) bad.push("side.mode 'leaf' needs `under`, the sheet that the turning page uncovers");
  const TH = heightOf(p) / 3, cover = mode === 'leaf' ? p.page : p.reverse?.leaf;
  ([['page', p.page], ['under', p.under], ['reverse.leaf', p.reverse?.leaf]] as [string, TSheet | undefined][]).forEach(([n, s]) => (s?.insets || []).forEach((q, i) => { if (q.media.type !== 'video') return;
    if (Math.floor(q.y / TH + 0.001) !== Math.floor((q.y + q.h) / TH - 0.001)) bad.push(`${n}.insets[${i}] is a clip across a crease (creases at y ${Math.round(TH)} and ${Math.round(2 * TH)}); use a photo or move it`);
    if ((s === cover || (mode === 'half' && s === p.page)) && !q.media.still) bad.push(`${n}.insets[${i}] is a clip on the sheet that turns: it needs media.still`); }));
  if (p.under?.horizon?.media.type === 'video' || p.page?.horizon?.media.type === 'video') bad.push('horizon.media must be a photo');
  (p.reverse?.top?.insets || []).forEach((q) => { const e = leadInFault(q.media, rf); if (e) bad.push(e); });
  if (p.loop && T && B && S) { const D = p.durationInFrames, TW = mode === 'half' ? W / 2 : W, q = p.loop.fill;
    bad.push(...loopFaults(p.loop, D, {x: 0, y: 0, w: TW, h: TH}, T.at, S.at + (S.frames || 44), D - S.at, !!r));
    K.forEach((k) => { if (k.frame > D) bad.push(`torch.keys: frame ${k.frame} lies after the end (${D})`); });
    if (q?.media?.src && q.w > 0) { const a = lastPlace(q, TH), v = loopView(q), va = {x: a.x + (v.x - q.x) * a.k, y: a.y + (v.y - q.y) * a.k, w: v.w * a.k, h: v.h * a.k};
      if (a.x < 0 || a.x + a.w > TW + 0.5) bad.push(`loop.fill.last must lie inside x 0-${TW}`);
      if (a.y < 0 || a.y + a.h > 3 * TH + 0.5 || Math.floor(a.y / TH + 0.001) !== Math.floor((a.y + a.h) / TH - 0.001)) bad.push(`loop.fill.last must lie inside one third of the sheet: it covers y ${Math.round(a.y)}-${Math.round(a.y + a.h)}, the creases are at ${Math.round(TH)} and ${Math.round(2 * TH)}`);
      const lastSheet = mode === 'half' ? p.page : p.under;
      ([['reverse.top', p.reverse?.top, v], [mode === 'half' ? 'page' : 'under', lastSheet, va]] as [string, TSheet | undefined, {x: number; y: number; w: number; h: number}][]).forEach(([n, s, z]) => { const say = (what: string) => bad.push(`${n}.${what} lies in the part of loop.fill that fills the frame. Move it, or put it in loop.fill.lines`);
        (s?.insets || []).forEach((i, k) => { if (boxesMeet(i, z)) say(`insets[${k}]`); (i.lines || []).forEach((l) => { if (boxesMeet(lineBox(l), z) && boxesMeet(i, z)) say(`insets[${k}] line "${l.text}"`); }); });
        (s?.lines || []).forEach((l) => { if (boxesMeet(lineBox({...l, shade: 0}), z)) say(`line "${l.text}"`); });
        (s?.sources || []).forEach((l) => { const e = l.size || 24; if (boxesMeet({x: l.x, y: l.y - e, w: 28 + l.text.length * e * 0.56, h: e * 1.7}, z)) say(`source "${l.text}"`); });
        if (s?.horizon) { const y = s.horizon.crease === 'upper' ? TH : 2 * TH; if (boxesMeet({x: 0, y, w: W, h: s.horizon.h ?? 3 * TH - y}, z)) say('horizon'); } }); } }
  if (bad.length) throw new Error('FoldTorch props: ' + bad.join('; ')); };

// ------------------------------------------------------------------------------------------------ the letter
export const FoldTorch: React.FC<FoldTorchProps> = (props) => {
  const f = useCurrentFrame(), {durationInFrames: D, seed = 'torch', folds, torch, loop, camera = {}, brand} = props, refold = endingOf(props);
  const H = heightOf(props), TH = H / 3, OV = loop ? 1 : 0.5, half = folds.side.mode === 'half', TW = half ? W / 2 : W, RA = refold?.at ?? D, RF = refold?.frames ?? 78, closing = f >= RA, lf = closing ? f - D : f;
  const T = {at: folds.top.at, n: folds.top.frames || 34}, B = {at: folds.bottom.at, n: folds.bottom.frames || 34}, S = {at: folds.side.at, n: folds.side.frames || 44}, q = (x: number) => RA + RF * x;
  const aT = closing ? reflap(f, q(0.6), D - 4, SHUT_T) : flap(f, T.at, T.n, SHUT_T), aB = closing ? reflap(f, q(0.4), q(0.72), SHUT_B) : flap(f, B.at, B.n, SHUT_B);
  const sideP = closing ? interpolate(f, [q(0.03), q(0.39)], [1, 0], CL) : interpolate(f, [S.at, S.at + S.n * 0.86], [0, 1], CL), settle = closing ? 0 : 5 * bump(f, S.at + S.n * 0.78, S.at + S.n);
  const sideOn = sideP > 0;

  // torch: eased between keys, with the sway of a hand in whole turns so that it loops; while the letter shuts it is a point, then frame 0's light
  const K = torch.keys, w = (2 * Math.PI * f) / D, g = (h: (k: (typeof K)[0]) => number, x: number) => (K.length === 1 ? h(K[0]) : interpolate(x, K.map((k) => k.frame), K.map(h), {...CL, easing: Easing.inOut(Easing.sin)}));
  const path = (h: (k: (typeof K)[0]) => number, mid: number) => (closing ? interpolate(f, [RA, q(0.3), q(0.56), D], [g(h, RA), mid, mid, g(h, 0)], {...CL, easing: Easing.inOut(Easing.sin)}) : g(h, f));
  const n1 = Math.max(1, Math.round(D / 74)), n2 = Math.max(1, Math.round(D / 47)), n3 = Math.max(2, Math.round(D / 19)), sway = torch.sway ?? 1, r0 = path((k) => k.r, torch.point ?? 56);
  const light: Light = {x: path((k) => k.x, TW / 2) + sway * (9 * Math.sin(w * n1) + 4 * Math.sin(w * n3 + 1) - 4 * Math.sin(1)), y: path((k) => k.y, 1.5 * TH) + sway * (7 * Math.sin(w * n2) + 3 * Math.sin(w * n3)), r: r0 * (1 + 0.012 * sway * Math.sin(w * n3)), dark: (torch.dark ?? 0.965) - (closing ? 0.05 * Math.sin(Math.PI * Math.min(1, (f - RA) / RF)) : 0), spin: torch.spin ?? -24};
  // loop: near the join the camera squares up to the opening picture (on the closed letter at frame 0, on the last sheet at the end) and the light rests on it.
  // Everything is measured in parts of that picture, so both ends give the same frame although the two sheets lie differently.
  const fill = loop?.fill, U = loopAmount(f, D, loop), head = f < D / 2, place = fill ? lastPlace(fill, TH) : null, view = fill ? loopView(fill) : null, mu = (a: number, b: number) => a + (b - a) * U;
  const goal = fill && view && place && U > 0 ? (() => { const cx = view.x + view.w / 2, cy = view.y + view.h / 2, k = head ? 1 : place.k; // where the middle of the view lies: on the page (px, py), and in space (y, z)
    return head ? {k, px: cx, py: TH + cy, x: cx, y: TH + OV - cy * cosD(aT) - 2 * sinD(aT), z: (19 * (1 - cosD(aT))) / 2 + cy * sinD(aT) - 2 * cosD(aT), tilt: -(180 - aT), s: (1080 / view.w) * (1 + (loop!.push ?? 0) * interpolate(f, [0, Math.max(6, loop!.hold ?? 6) + 10], [0, 1], {...CL, easing: Easing.inOut(Easing.sin)})), r: 0.72 * view.h}
      : {k, px: place.x + (cx - fill.x) * k, py: place.y + (cy - fill.y) * k, x: place.x + (cx - fill.x) * k, y: place.y + (cy - fill.y) * k, z: 0, tilt: 0, s: 1080 / (view.w * k), r: 0.72 * view.h * k}; })() : null;
  if (goal) { const calm = 0.2 * goal.k, sx = light.x - path((k) => k.x, 0), sy = light.y - path((k) => k.y, 0), pulse = light.r / r0; // the hand's sway shrinks with the view
    light.x = mu(light.x - sx, goal.px) + sx * mu(1, calm); light.y = mu(light.y - sy, goal.py) + sy * mu(1, calm); light.r = Math.exp(Math.log(r0) * (1 - U) + Math.log(goal.r) * U) * pulse; }
  const flat = (ox: number, oy: number): Local => ({cx: light.x - ox, cy: light.y - oy, sx: 1, sy: 1});
  const slope = (a: number) => Math.max(0.16, Math.abs(cosD(a)));

  // which clips run: two at most, the surface that appeared last goes first
  const cover = half ? 'leaf' : 'page', sheets: Record<string, TSheet | undefined> = {top: props.reverse?.top, bottom: props.reverse?.bottom, leaf: props.reverse?.leaf, page: props.page, under: props.under};
  const third = (n: TInset) => Math.min(2, Math.floor(n.y / TH + 0.001)), born = (id: string, n: TInset) => (id === 'top' ? 0 : id === 'bottom' ? T.at + 3 : id === cover ? (third(n) === 0 ? T.at + Math.round(T.n * 0.3) : B.at + Math.round(B.n * 0.3)) : S.at);
  const since = (id: string, i: number) => { const n = sheets[id]!.insets![i]; return Math.max(born(id, n), n.at ?? 0); };
  const seen = (id: string, n: TInset) => (id === 'top' ? aT > 88 : id === 'bottom' ? aB > 88 && aT < SHUT_T - 0.5 : id === cover ? sideP < 1 && (third(n) === 0 ? aT < 92 : third(n) === 1 ? aB < SHUT_B - 0.5 && aT < SHUT_T - 0.5 : aB < 92) : id === 'leaf' ? false : sideOn);
  const table: Record<string, VideoMode> = {}; let budget = fill?.media.type === 'video' && (aT > 88 || sideOn) ? 1 : 2;
  Object.entries(sheets).flatMap(([id, s]) => (s?.insets || []).map((n, i) => ({id, i, n}))).filter(({id, n}) => n.media.type === 'video' && seen(id, n)).sort((a, b) => (closing ? Number(b.id === 'top') - Number(a.id === 'top') : 0) || since(b.id, b.i) - since(a.id, a.i))
    .forEach(({id, i, n}) => { const turning = id === cover && sideOn; if (turning || (closing && id !== 'top' && n.media.still)) { table[id + i] = 'off'; return; } if (budget > 0) { budget--; table[id + i] = closing && id !== 'top' ? 'held' : 'live'; } });
  const c: Ctx = {f, lf, H, light, fonts: {line: 'type', big: 'type', source: 'type', ...(props.fonts || {})}, grade: props.grade ?? 'grayscale(1) contrast(1.06)', mode: (id, i) => table[id + i] || 'off', since, RA, RF, closing, opening: 'top', glow: interpolate(light.r, [50, 260], [0, 1], CL), card: fill && place ? {q: fill, first: 'top', last: half ? 'page' : 'under', at: place, D, lead: D - S.at, U} : undefined};

  // camera: close on the folded letter, then back far enough for the page
  const ease = {...CL, easing: Easing.bezier(0.35, 0, 0.2, 1)}, o1 = closing ? interpolate(f, [q(0.62), D - 3], [1, 0], ease) : interpolate(f, [T.at + 4, T.at + T.n], [0, 1], ease), o2 = closing ? interpolate(f, [q(0.42), q(0.76)], [1, 0], ease) : interpolate(f, [B.at + 4, B.at + B.n], [0, 1], ease);
  const oS = closing ? interpolate(f, [q(0.03), q(0.41)], [1, 0], ease) : interpolate(f, [S.at + 4, S.at + S.n], [0, 1], ease), mixv = (a: number, b: number, u: number) => a + (b - a) * u, L0 = {x: TW / 2, y: 1.5 * TH, s: half ? 1.78 : 1.06, sx: half ? 500 : 514, sy: 700}, L1 = {x: TW / 2, y: H / 2, s: half ? 1.3 : 1, sx: 490, sy: half ? 900 : 190 + H / 2}, L2 = {x: W / 2, y: H / 2, s: 1, sx: 490, sy: 190 + H / 2};
  const u = 0.45 * o1 + 0.55 * o2, cam = (['x', 'y', 's', 'sx', 'sy'] as const).reduce((m, k) => ({...m, [k]: mixv(mixv(L0[k], L1[k], u), L2[k], oS)}), {} as typeof L0);
  if (camera.keys?.length) { const C = camera.keys, h = (e: (k: (typeof C)[0]) => number) => (C.length === 1 ? e(C[0]) : interpolate(f, C.map((k) => k.frame), C.map(e), {...CL, easing: Easing.inOut(Easing.sin)})); cam.x = h((k) => k.x); cam.y = h((k) => k.y); cam.s = h((k) => k.scale); cam.sx = 490; cam.sy = 768; }
  else { const zm = path((k) => k.zoom ?? 1, 1), v = Math.min(1, (zm - 1) / 0.35); if (zm > 1) { cam.x += (path((k) => k.x, TW / 2) - cam.x) * v; cam.y += (path((k) => k.y, 1.5 * TH) - cam.y) * v; cam.sx += (468 - cam.sx) * v; cam.sy += (740 - cam.sy) * v; cam.s *= zm; } }
  let depth = 0, tilt = (camera.tilt ?? 5) + 3 * (1 - u);
  if (goal) { const s = Math.exp(Math.log(cam.s) * (1 - U) + Math.log(goal.s) * U), v = (s - cam.s) / (goal.s - cam.s), mv = (a: number, b: number) => a + (b - a) * v, qx = cam.sx + cam.s * (goal.x - cam.x), qy = cam.sy + cam.s * (goal.y - cam.y); // the middle of the view travels straight to the middle of the frame
    cam.x = mv(cam.x, goal.x); cam.y = mv(cam.y, goal.y); cam.sx = mv(qx, 540) - s * (goal.x - cam.x); cam.sy = mv(qy, 960) - s * (goal.y - cam.y); cam.s = s; depth = goal.z * U; tilt = mu(tilt, goal.tilt); }
  const drift = (camera.drift ?? 4) * (1 - U), dx = Math.sin(w * n1) * drift, dy = Math.sin(w * n2) * drift * 0.7, lift = sinD(Math.min(180, aT)) + sinD(Math.min(180, aB));

  // ---- the thirds. While the side fold is shut each carries both sheets; what faces us is the upper one
  const baseId = half ? 'page' : 'under', topId = sideOn ? baseId : cover, sheetW = topId === 'leaf' ? TW : W, full = {w: sheetW, h: H};
  const edge = (h: number, at: Local) => <>{[2, 1].map((k) => <div key={k} style={{position: 'absolute', left: 0, top: 0, width: TW + (sideOn ? 0 : k * 4.5), height: h, transform: `translateZ(${-k * 1.6}px)`, background: k === 2 ? '#77756f' : '#aaa8a1', overflow: 'hidden'}}><Beam l={light} at={at} k={1} /></div>)}</>;
  const shadowOn = (a: number, from: 'top' | 'bottom') => { const s = sinD(a); if (s < 0.02) return null; const reach = TH * Math.max(0, -cosD(a)) + 40 + 170 * s; return <div style={{position: 'absolute', left: 0, right: 0, [from]: 0, height: Math.min(TH, reach), background: `linear-gradient(${from === 'top' ? 180 : 0}deg, rgba(4,4,6,${0.78 * s}), rgba(4,4,6,${0.6 * s}) 62%, rgba(4,4,6,0))`}} />; };
  const panel = {w: TW, h: TH}, kT = goal && head ? mu(slope(aT), 1) : slope(aT), kB = slope(aB);
  const middle = <div style={{position: 'absolute', left: 0, top: TH, width: TW, height: TH, transformStyle: 'preserve-3d'}}>{edge(TH, flat(0, TH))}
    <div style={{position: 'absolute', inset: 0}}><Slice c={c} id={topId} s={sheets[topId]} full={full} win={{x: 0, y: TH, w: TW, h: TH}} beam={flat(0, TH)} over={<><Crease side="top" seed={seed + 'a'} len={TW} /><Crease side="bottom" seed={seed + 'b'} len={TW} />{shadowOn(aT, 'top')}{shadowOn(aB, 'bottom')}</>} /></div></div>;
  const topFlap = <div style={{position: 'absolute', left: 0, top: 0, width: TW, height: TH + OV, transformOrigin: '50% 100%', transformStyle: 'preserve-3d', transform: `translateZ(${(19 * (1 - cosD(aT))) / 2}px) rotateX(${-aT}deg)`}}>
    {aT < 90 ? <>{edge(TH, {cx: light.x, cy: TH - (TH - light.y) / kT, sx: 1, sy: 1 / kT})}<div style={{position: 'absolute', inset: 0, backfaceVisibility: 'hidden'}}><Slice c={c} id={topId} s={sheets[topId]} full={full} win={{x: 0, y: 0, w: TW, h: TH + OV}} beam={{cx: light.x, cy: TH - (TH - light.y) / kT, sx: 1, sy: 1 / kT}} over={<><Slope a={aT} from="bottom" /><Crease side="bottom" seed={seed + 'c'} len={TW} /></>} /></div></>
      : <div style={{position: 'absolute', inset: 0, transform: 'translateZ(-2px) rotateX(180deg)', backfaceVisibility: 'hidden'}}><Slice c={c} id="top" s={sheets.top} full={panel} win={{x: 0, y: 0, w: TW, h: TH + OV}} beam={{cx: light.x, cy: (light.y - TH) / kT, sx: 1, sy: 1 / kT}} over={<><Slope a={aT} from="top" /><Crease side="top" seed={seed + 'd'} len={TW} /><Edge /></>} /></div>}
  </div>;
  const bottomFlap = <div style={{position: 'absolute', left: 0, top: 2 * TH - OV, width: TW, height: TH + OV, transformOrigin: '50% 0%', transformStyle: 'preserve-3d', transform: `translateZ(${(4 * (1 - cosD(aB))) / 2}px) rotateX(${aB}deg)`}}>
    {aB < 90 ? <>{edge(TH, {cx: light.x, cy: (light.y - 2 * TH) / kB, sx: 1, sy: 1 / kB})}<div style={{position: 'absolute', inset: 0, backfaceVisibility: 'hidden'}}><Slice c={c} id={topId} s={sheets[topId]} full={full} win={{x: 0, y: 2 * TH - OV, w: TW, h: TH + OV}} beam={{cx: light.x, cy: (light.y - 2 * TH) / kB, sx: 1, sy: 1 / kB}} over={<><Slope a={aB} from="top" /><Crease side="top" seed={seed + 'e'} len={TW} /></>} /></div></>
      : <div style={{position: 'absolute', inset: 0, transform: 'translateZ(-2px) rotateX(180deg)', backfaceVisibility: 'hidden'}}><Slice c={c} id="bottom" s={sheets.bottom} full={panel} win={{x: 0, y: 0, w: TW, h: TH + OV}} beam={{cx: light.x, cy: TH - (2 * TH - light.y) / kB, sx: 1, sy: 1 / kB}} over={<><Slope a={aB} from="bottom" />{shadowOn(aT, 'top')}<Crease side="bottom" seed={seed + 'g'} len={TW} /><Edge /></>} /></div>}
  </div>;

  // ---- the sideways fold: a sheet of narrow strips, so the paper bends as it turns
  const dir = half ? -1 : 1, sw = TW / STRIPS, hx = half ? W / 2 : 0, END = half ? 180 : 171, phi = Array.from({length: STRIPS}, (_, j) => Math.max(0, bendAt(sideP, j / (STRIPS - 1), END) - settle * (half ? 1 : 0.6) * (j / STRIPS)));
  const X: number[] = []; { let x = hx; for (let j = 0; j < STRIPS; j++) { X.push(x); x += dir * sw * cosD(phi[j]); } }
  const strip = (j: number): React.ReactNode => { if (j >= STRIPS) return null; const a = phi[j], k = slope(a), t = ((light.x - X[j]) * dir) / (cosD(a) < 0 ? -k : k), d = a - (j ? phi[j - 1] : 0), front = a < 90;
    const px = (rev: boolean) => (rev ? TW - (j + 1) * sw : j * sw); // where this strip lies on a sheet whose hinge is on its right (rev) or left
    const aSide = half ? {id: 'leaf', x: px(true), cx: sw - t} : {id: 'page', x: px(false), cx: t}, bSide = half ? {id: 'page', x: W / 2 + px(false), cx: t} : {id: 'leaf', x: px(true), cx: sw - t}, v = front ? aSide : bSide, fw = v.id === 'leaf' ? TW : W;
    const creases = <>{[TH, 2 * TH].map((y, i) => <React.Fragment key={i}><div style={{position: 'absolute', left: 0, right: 0, top: y - 34, height: 34}}><Crease side="bottom" seed="s" len={1} /></div><div style={{position: 'absolute', left: 0, right: 0, top: y, height: 34}}><Crease side="top" seed="s" len={1} /></div></React.Fragment>)}</>;
    // shade runs on from strip to strip, so that the bend shows no bands
    const near = (phi[Math.max(0, j - 1)] + a) / 2, far = (a + phi[Math.min(STRIPS - 1, j + 1)]) / 2, dark = (z: number) => (z < 90 ? 0.5 : 0.62) * sinD(z), shine = (z: number) => 0.13 * bump(z, 2, 78), rightward = (dir > 0) === front;
    const run = (rgb: string, h: (z: number) => number) => `linear-gradient(${rightward ? 90 : 270}deg, rgba(${rgb},${h(near)}), rgba(${rgb},${h(far)}))`;
    return <div style={{position: 'absolute', left: j === 0 ? 0 : dir > 0 ? sw : -sw, top: 0, width: sw, height: H, transformOrigin: dir > 0 ? '0% 50%' : '100% 50%', transformStyle: 'preserve-3d', transform: `rotateY(${-dir * d}deg)`}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: sw + 0.6, height: H, marginLeft: dir > 0 ? 0 : -0.6, transform: front ? undefined : 'rotateY(180deg)'}}>
        <Slice c={c} id={v.id} s={sheets[v.id]} full={{w: fw, h: H}} win={{x: v.x, y: 0, w: sw + 0.6, h: H}} beam={{cx: v.cx, cy: light.y, sx: 1 / k, sy: 1}} over={<>{creases}<div style={{position: 'absolute', inset: 0, background: `${run('255,255,250', shine)}, ${run('6,6,8', dark)}`}} />{half && j === 0 && !front ? <Crease side="left" seed="v" len={H} /> : null}</>} />
      </div>{strip(j + 1)}</div>; };
  const leafShadow = sideOn && sideP < 1 ? (() => { const ex = X[STRIPS - 1] + dir * sw * cosD(phi[STRIPS - 1]), hgt = sinD(phi[Math.floor(STRIPS * 0.6)]), lo = Math.max(0, Math.min(hx, ex)), hi = Math.min(half ? W / 2 : W, Math.max(hx, ex) + 60 + 260 * hgt); return <div style={{position: 'absolute', left: 0, top: 0, width: half ? W / 2 : W, height: H, transform: 'translateZ(1.2px)', overflow: 'hidden'}}><div style={{position: 'absolute', left: half ? lo - 60 : 0, top: 0, bottom: 0, width: half ? W / 2 - lo + 60 : hi, background: `linear-gradient(${half ? 270 : 90}deg, rgba(4,4,6,${0.75 * hgt + 0.1}), rgba(4,4,6,${0.6 * hgt}) 65%, rgba(4,4,6,0))`}} /></div>; })() : null;

  // desk, loose prints, air
  const DW = 2700, DH = 3420, ox = -(DW - W) / 2, oy = -(DH - H) / 2, laid = {x: 0, y: aT > 90 ? TH : 0, w: half && !sideOn ? TW : half ? W * Math.max(0.5, sideP) : W, b: aB > 90 ? 2 * TH : H};
  const desk = <div style={{position: 'absolute', left: ox, top: oy, width: DW, height: DH, transform: 'translateZ(-9px)', overflow: 'hidden', background: '#2a2927'}}>
    <Img src={staticFile('fold/desk_blotter.png')} style={{position: 'absolute', left: 0, top: 0, width: DW, height: DH, filter: `grayscale(1) brightness(${1.75 * (torch.desk ?? 1)}) contrast(1.1)`}} />
    {[false, true].map((own) => <React.Fragment key={String(own)}>{own ? <Beam l={{...light, dark: Math.min(0.97, light.dark)}} at={flat(ox, oy)} /> : null}{(props.prints || []).map((p, i) => (p.lit != null) !== own ? null : <div key={i} style={{position: 'absolute', left: p.x - ox, top: p.y - oy, width: p.w, height: p.h, transform: `rotate(${p.rotate || 0}deg)`, background: '#d9d7d0', boxShadow: '4px 8px 16px rgba(0,0,0,0.65)'}}><div style={{position: 'absolute', inset: 16, overflow: 'hidden'}}><Img src={file(p.src)} style={{width: '100%', height: '100%', objectFit: 'cover', filter: props.grade ?? 'grayscale(1) contrast(1.06)'}} /></div>{own ? <Beam l={light} at={flat(p.x, p.y)} k={1 - p.lit! * c.glow} /> : null}</div>)}</React.Fragment>)}
    <div style={{position: 'absolute', left: laid.x - ox + 6, top: laid.y - oy + 8, width: laid.w, height: laid.b - laid.y, boxShadow: `0 0 26px 12px rgba(0,0,0,0.75), ${(470 - light.x) * 0.03}px ${18 + 40 * lift}px ${46 + 70 * lift}px 14px rgba(0,0,0,0.6)`}} />
  </div>;
  const haze = (torch.haze ?? 1) * (1 - U); // no dust in the air at the join
  const air = haze ? <>{Array.from({length: 34}, (_, k) => { const a = 2 * Math.PI * random(seed + 'pa' + k), t = Math.max(1, Math.round(rnd(seed + 'pt' + k, 1, 3))), x = random(seed + 'px' + k) * W + 60 * Math.sin(w * t + a), y = random(seed + 'py' + k) * H + 46 * Math.cos(w * t + a), d = Math.hypot(x - light.x, y - light.y) / Math.max(1, light.r), o = Math.max(0, 1 - d) * rnd(seed + 'po' + k, 0.2, 0.75) * haze, s = rnd(seed + 'ps' + k, 2.5, 7);
      return o > 0.02 ? <div key={k} style={{position: 'absolute', left: x, top: y, width: s, height: s, borderRadius: s, transform: `translateZ(${rnd(seed + 'pz' + k, 170, 420)}px)`, background: `radial-gradient(closest-side, rgba(255,255,255,${o}), rgba(255,255,255,0))`}} /> : null; })}</> : null;
  // the glow in the air is laid over the finished picture: as a plane in the scene, the turning page would cut through it
  const hs = cam.s, hz = haze ? <div style={{position: 'absolute', left: cam.sx + dx + (light.x - cam.x) * hs - light.r * 2.4 * hs, top: cam.sy + dy + (light.y - cam.y) * hs - light.r * 2.4 * hs, width: light.r * 4.8 * hs, height: light.r * 4.8 * hs, background: `radial-gradient(closest-side, rgba(236,240,250,${0.05 * haze}), rgba(236,240,250,${0.034 * haze}) 34%, rgba(236,240,250,0))`}} /> : null;
  // the browser draws words in a moving 3D scene softly and sharpens them in one frame when it stops. So a flat, sharp copy of the opening picture fades in over
  // the last 8 frames of the push in, stays through the join and the hold, and fades out over the first 8 frames of the pull back
  const hold = Math.max(LOOP_HOLD, loop?.hold ?? 0), SW = {...CL, easing: Easing.inOut(Easing.sin)}, sharp = !goal ? 0 : head ? interpolate(f, [hold, hold + 8], [1, 0], SW) : interpolate(f, [D - LOOP_HOLD - 8, D - LOOP_HOLD], [0, 1], SW);
  const flatCopy = sharp > 0 && goal && fill && view && place && c.card ? (() => { const k = head ? 1 : place.k, z = cam.s * k, X = 5, bx = head ? fill.x : place.x, by = head ? TH + fill.y : place.y;
    return <div style={{position: 'absolute', left: cam.sx + dx + cam.s * (goal.x - cam.x) - z * (view.x - fill.x + view.w / 2), top: cam.sy + dy + cam.s * (goal.y - cam.y) - z * (view.y - fill.y + view.h / 2), width: 1, height: 1, opacity: sharp}}><div style={{position: 'absolute', left: 0, top: 0, width: fill.w, height: fill.h, zoom: X, transformOrigin: '0 0', transform: `scale(${z / X})`}}>
      <LoopPicture q={{...fill, media: {grade: c.grade, ...fill.media}}} lf={head ? f : f - D} lead={c.card.lead} start={head ? 0 : D - c.card.lead} pal={PAL} fonts={c.fonts} font="type"><Beam l={{...light, r: light.r / k}} at={{cx: (light.x - bx) / k, cy: (light.y - by) / k, sx: 1, sy: 1}} k={1 - (fill.lit ?? 0.7) * (c.glow + (1 - c.glow) * U)} /></LoopPicture></div></div>; })() : null;
  // the grain changes every second frame; with loop the last frame and frame 0 are one such pair
  const gi = loop ? Math.floor(((f + 1) % D) / 2) : Math.floor(f / 2), gx = Math.floor(random('gx' + gi) * 600), gy = Math.floor(random('gy' + gi) * 600);

  return <AbsoluteFill style={{background: '#050506', overflow: 'hidden'}}>
    <AbsoluteFill style={{perspective: 2400, perspectiveOrigin: '50% 40%'}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: W, height: H, transformOrigin: '0 0', transformStyle: 'preserve-3d', transform: `translate3d(${cam.sx + dx}px, ${cam.sy + dy}px, 0) scale(${cam.s * (1 - 0.03 * bump(sideP, 0, 1))}) rotateX(${tilt}deg) rotateY(${Math.sin(w * n1) * 0.8 * (1 - U)}deg) rotateZ(${-1.1 * (1 - oS) * (1 - U)}deg) translate3d(${-cam.x}px, ${-cam.y}px, ${-depth}px)`}}>
        {desk}{middle}{bottomFlap}{topFlap}
        {leafShadow}
        {sideOn ? <div style={{position: 'absolute', left: half ? W / 2 - sw : 0, top: 0, width: sw, height: H, transformStyle: 'preserve-3d', transform: 'translateZ(2.4px)'}}>{strip(0)}</div> : null}
        {air}
      </div>
    </AbsoluteFill>
    {flatCopy}
    {hz}
    {props.grain === 0 ? null : <div style={{position: 'absolute', inset: 0, opacity: (props.grain ?? 0.5) * 0.2, backgroundSize: '1280px 1280px', backgroundImage: `url(${staticFile('fold/film_grain.png')})`, backgroundPosition: `${gx}px ${gy}px`}} />}
    {props.grain === 0 ? null : <Img src={staticFile('fold/film_grain.png')} style={{position: 'absolute', width: 1, height: 1, opacity: 0}} />}
    {brand?.show ? <div style={{position: 'absolute', left: brand.x ?? 48, top: brand.y ?? 296, opacity: brand.opacity ?? 0.5}}><MarkerMark size={brand.size ?? 92} flat /></div> : null}
    {props.debug ? <SafeGuide /> : null}
    <FoldAudio audio={props.audio} />
  </AbsoluteFill>;
};

/** The worn outer edge of a sheet seen from behind. */
const Edge: React.FC = () => <div style={{position: 'absolute', inset: 0, boxShadow: 'inset 0 0 0 1px rgba(255,255,255,0.5), inset 0 0 22px rgba(30,28,22,0.28)'}} />;
