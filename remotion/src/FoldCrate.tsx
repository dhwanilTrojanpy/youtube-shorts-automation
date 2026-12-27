// THE FOLD, sideways: a cargo form that opens like a crate. Pairs of doors hinged on the outer edges open one behind the other,
// then either close in reverse order to frame 0 (refold) or push into the opening picture on the last layer (loop). 1080 x 1920, 30 fps. Guide: docs/FOLD_ENGINE.md.
//
// COORDINATES
//   layer px  : 1040 x 1500, (0,0) = the top left corner of the doors. At rest screen x = 80 + 0.885 x, screen y = 518 + 0.885 y, give or
//               take a few px for the drift. Everything to be read: layer x 20-890, y 10-810. Pictures may run on to 1440.
//   docket    : the fixed strip above the doors (never opens). It holds the blank line, in view from frame 0.
//   The seam runs down x = 520. Keep faces and key words off it on every layer but the last (which has no doors).
//
// PROPS (* = needed). Panels are the same shape as FoldStrip panels (regions, media, drawing, window, lines, sourceLine, paths, counters, light).
//   layout             'full' = the frame-filling version with its own props: see FoldCrateFull.tsx. Leave out for everything below
//   durationInFrames*  with a refold it must equal refold.at + refold.frames
//   seed, background {src, blur, dark}, fonts {line, big, source}, brand, audio, debug: as FoldStrip
//   palette            {paper, paperEdge, ink, accent (= brass), text, carbon}
//   layers*[]          a FoldStrip panel plus:
//     openAt           frame at which THIS layer's own doors start to open. Every layer needs it except the last, which is solid
//     openFrames       default 38 (34-46)
//     form             true | {x, y, w, h}: draw the form's boxes here (on layer 0 this is the cover)
//     latchY           height of the brass latch on the seam (default 960); null = none
//     tab              one short word or number on the index tab (default: the layer's number). Tabs left = pairs still shut
//     A layer with a clip AND doors needs media.still = the frame on which the clip stops when the doors move.
//   form*              {title, fields: [{label, value, typeAt?, wide?}], blank: {label, value, typeAt*, perChar=2.4, size=60}, illustration='Illustration'}
//                       Boxes run in two columns that never cross the seam. No emblem, letterhead, signature or serial number: keep it so.
//   stamp              {text, sub?, at, layer? (leave out = on the docket), x, y, rotate=-8, size=58, colour}: our own ink mark
//   camera             {drift=7, yaw=1.7, push=0.03, dip=0.075}
//   refold             {at, frames=54, stagger=6}: the doors shut again. Give either refold or loop
//   loop               {fill, pullBack=36, pushIn=40}: no shutting. The last frame runs straight into frame 0
//     fill*            {x, y, w, h, media, lines?, focus=[0.5, 0.5], zoomRate=0.024}: THE OPENING PICTURE, in layer px (inside x 30-1010, y 30-1440).
//                       Describe it here only. The engine draws it on layer 0 and again, at the same place, on the last layer.
//                       Its 9:16 part (placed by focus: across, down) fills the frame at frame 0 and at the end; tall boxes are enlarged least.
//                       lines with at 0 are there at both ends; a line with at 10 or later is seen only after the opening.
//                       zoomRate = growth per second; it replaces media.zoom. A clip needs media.still and trimBefore of at least the frames for which
//                       the last layer is in view, times playbackRate.
//     pullBack         frame at which the camera has reached the normal view. Layer 0 may open from here on
//     pushIn           length of the last move, in frames. Typing, stamps and doors must be done before it
//     Both layers may hold other things beside the picture (other pictures, form, lines), but nothing inside the part that fills the frame (checked).
//     A seam or latch: if that part crosses x = 520 the seam is left out until the camera is half way back. Move the latch out of it, or latchY null.
import React, {useMemo} from 'react';
import {AbsoluteFill, Easing, Img, interpolate, random, useCurrentFrame} from 'remotion';
import {Fibre, PanelFace, PrintedLine, SafeGuide, Slabs, foldLook, fontOf} from './FoldStrip';
import type {FPalette, FPanel, FRect, FoldLook, FoldStripProps, VideoMode} from './FoldStrip';
import {MarkerMark} from './LongformBrand';
import {CL, FoldAudio, LoopPicture, boxesMeet, bump, endingOf, file, leadIn, leadInFault, lineBox, loopAmount, loopFaults, loopView, mixHex, rnd, sinD} from './FoldParts';
import type {FoldLoop} from './FoldParts';
import {FoldCrateFull, checkFoldCrateFull} from './FoldCrateFull';
import type {FullCrateProps} from './FoldCrateFull';

export type CrateLayer = FPanel & {openAt?: number; openFrames?: number; form?: true | FRect; latchY?: number | null; tab?: string};
export type CrateForm = {title?: string; fields: {label: string; value: string; typeAt?: number; wide?: boolean}[]; blank: {label: string; value: string; typeAt: number; perChar?: number; size?: number}; illustration?: string};
export type CrateStamp = {text: string; sub?: string; at: number; layer?: number; x: number; y: number; rotate?: number; size?: number; colour?: string};
export type FoldCrateProps = {
  layout?: 'full'; durationInFrames: number; seed?: string; background?: FoldStripProps['background']; palette?: Partial<FPalette & {carbon: string}>; fonts?: FoldStripProps['fonts'];
  layers: CrateLayer[]; form: CrateForm; stamp?: CrateStamp; camera?: {drift?: number; yaw?: number; push?: number; dip?: number};
  refold?: {at: number; frames?: number; stagger?: number; fallback?: boolean}; loop?: FoldLoop; audio?: FoldStripProps['audio']; brand?: FoldStripProps['brand']; debug?: boolean;
};
type Pal = FPalette & {carbon: string};

const W = 1040, H = 1500, HALF = W / 2, DEP = 40, S0 = 0.885, LEFT = 80, TOP = 518, CARD = 7;
const DK = {top: -346, h: 290}; // docket strip, layer px
const PAL: Pal = {paper: '#EDE6D0', paperEdge: '#C7B88F', ink: '#1B1B1B', accent: '#B08D3C', text: '#FFF8E6', carbon: '#1F3A68'};
const FULL: FRect = {x: 30, y: 30, w: 980, h: 620};

// ------------------------------------------------------------------------------------------------ doors
/** 0 = shut, `open` = folded back. A tug at the latch, the swing, past the stop, back, rest. */
export const doorAngle = (f: number, at: number, frames: number, open: number, look: FoldLook) => {
  const t = ((f - at) * 30) / frames;
  if (t <= 0) return 0;
  if (t <= 4) return interpolate(t, [0, 4], [0, 5], {...CL, easing: Easing.out(Easing.quad)});
  if (t <= 22) return interpolate(t, [4, 22], [5, open + look.over + 2], {...CL, easing: Easing.bezier(0.5, 0.06, 0.55, 1)});
  if (t <= 26.5) return interpolate(t, [22, 26.5], [open + look.over + 2, open - look.back], {...CL, easing: Easing.inOut(Easing.quad)});
  return interpolate(t, [26.5, 30], [open - look.back, open], {...CL, easing: Easing.inOut(Easing.quad)});
};
/** Shutting: lifts, falls to, one small rebound off the card behind it. */
const shutAngle = (f: number, at: number, frames: number, open: number) => { const t = (f - at) / frames;
  if (t <= 0) return open; if (t >= 1) return 0;
  return t < 0.8 ? interpolate(t, [0, 0.8], [open, 0], {...CL, easing: Easing.bezier(0.5, 0, 0.7, 1)}) : 2.2 * Math.sin(Math.PI * ((t - 0.8) / 0.2)); };
const restAngle = (k: number) => 167 - 7 * k;

/** Light on a turning door. side -1 = hinge on the left. Nothing once it is shut. */
export const DoorShade: React.FC<{a: number; side: number}> = ({a, side}) => {
  const s = sinD(Math.min(90, a)); if (s < 0.004) return null;
  const dir = side < 0 ? 90 : 270, lit = 0.8 * Math.pow(s, 1.15), g = interpolate(a, [0, 14, 45, 80], [0, 0.26, 0.2, 0], CL), at = interpolate(a, [0, 80], [100, 45], CL);
  return <>
    <div style={{position: 'absolute', inset: 0, background: `linear-gradient(${dir}deg, rgba(10,8,4,${lit}), rgba(10,8,4,${lit * 0.62}) 50%, rgba(10,8,4,${lit * 0.4}))`}} />
    <div style={{position: 'absolute', inset: 0, background: `linear-gradient(${dir}deg, rgba(255,244,214,0) ${at - 30}%, rgba(255,244,214,${g}) ${at}%, rgba(255,244,214,0) ${at + 26}%)`}} />
  </>;
};

/** The back of a door: a carbon copy sheet. Blue, waxy, with worn pressure lines. Drawn as seen, so nothing is mirrored. */
const CarbonBack: React.FC<{pal: Pal; seed: string; a: number; side: number}> = ({pal, seed, a, side}) => {
  const sheen = interpolate(a, [90, 170], [20, 78], CL), dark = 0.55 * sinD(a);
  return <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: pal.carbon}}>
    <div style={{position: 'absolute', inset: 0, background: `linear-gradient(${side < 0 ? 100 : 80}deg, ${mixHex(pal.carbon, '#0a1222', 0.45)}, ${mixHex(pal.carbon, '#6f8fc4', 0.22)} ${sheen}%, ${mixHex(pal.carbon, '#0a1222', 0.3)})`}} />
    <svg width={HALF} height={H} style={{position: 'absolute', inset: 0}}>
      {Array.from({length: 9}, (_, k) => <rect key={k} x={34} y={70 + k * 160} width={HALF - 68} height={124} fill="none" stroke="rgba(190,210,245,0.13)" strokeWidth={2.4} />)}
      {Array.from({length: 26}, (_, k) => { const x = random(seed + 'cx' + k) * HALF, y = random(seed + 'cy' + k) * H; return <path key={k} d={`M ${x} ${y} l ${rnd(seed + 'cl' + k, 20, 120)} ${rnd(seed + 'cm' + k, -40, 40)}`} stroke={`rgba(210,225,255,${rnd(seed + 'co' + k, 0.03, 0.11)})`} strokeWidth={rnd(seed + 'cw' + k, 0.8, 3)} />; })}
    </svg>
    <Fibre o={0.55} flip />
    <div style={{position: 'absolute', inset: 0, background: `rgba(4,6,12,${dark})`, boxShadow: `inset 0 0 0 7px ${pal.paper}, inset 0 0 26px 8px rgba(3,6,14,0.55)`}} />
  </div>;
};

/** Brass latch across the seam. turn 0 = locked, 1 = a quarter turn, free. */
const Latch: React.FC<{y: number; turn: number; brass: string}> = ({y, turn, brass}) => { const hi = mixHex(brass, '#fff3c9', 0.65), lo = mixHex(brass, '#2a1a02', 0.55); return (
  <svg width={190} height={190} style={{position: 'absolute', left: HALF - 95, top: y - 95, overflow: 'visible'}}>
    <defs><linearGradient id="cr_br" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={hi} /><stop offset="0.45" stopColor={brass} /><stop offset="1" stopColor={lo} /></linearGradient>
      <radialGradient id="cr_kn" cx="0.36" cy="0.32" r="0.8"><stop offset="0" stopColor="#fff6d8" /><stop offset="0.3" stopColor={hi} /><stop offset="0.75" stopColor={brass} /><stop offset="1" stopColor={lo} /></radialGradient></defs>
    <circle cx={100} cy={105} r={44} fill="rgba(0,0,0,0.35)" /><circle cx={95} cy={95} r={42} fill="url(#cr_br)" stroke={lo} strokeWidth={2} /><circle cx={95} cy={95} r={35} fill="none" stroke="rgba(60,38,4,0.5)" strokeWidth={1.6} />
    <g transform={`rotate(${turn * 90} 95 95)`}><rect x={13} y={83} width={172} height={34} rx={15} fill="rgba(0,0,0,0.4)" /><rect x={10} y={78} width={170} height={33} rx={15} fill="url(#cr_br)" stroke={lo} strokeWidth={1.6} /><rect x={20} y={82} width={150} height={6} rx={3} fill="rgba(255,248,220,0.55)" /></g>
    <circle cx={95} cy={95} r={16} fill="url(#cr_kn)" stroke={lo} strokeWidth={1.4} /><path d="M 85 100 L 105 90" stroke={lo} strokeWidth={4} strokeLinecap="round" />
  </svg>); };

export const Plate: React.FC<{x: number; y: number; w: number; h: number; brass: string; right?: boolean}> = ({x, y, w, h, brass, right}) => (
  <div style={{position: 'absolute', left: x, top: y, width: w, height: h, borderRadius: 5, background: `linear-gradient(${right ? 260 : 100}deg, ${mixHex(brass, '#2a1a02', 0.4)}, ${mixHex(brass, '#fff3c9', 0.5)} 34%, ${brass} 62%, ${mixHex(brass, '#2a1a02', 0.5)})`, boxShadow: '0 4px 9px rgba(0,0,0,0.5), inset 0 0 0 1px rgba(40,24,2,0.6)'}}>
    {[0.2, 0.8].map((q) => <div key={q} style={{position: 'absolute', left: w / 2 - 6, top: h * q - 6, width: 12, height: 12, borderRadius: 6, background: `radial-gradient(circle at 35% 30%, #fff3c9, ${brass} 50%, #4a3208)`, boxShadow: '0 1px 2px rgba(0,0,0,0.6)'}} />)}
  </div>);

// ------------------------------------------------------------------------------------------------ typewriter, form, stamp
/** Struck one character at a time: uneven height and ink, with the soft blue second strike of a carbon copy. */
export const Typed: React.FC<{text: string; n: number; size: number; pal: Pal; seed: string; caret?: boolean}> = ({text, n, size, pal, seed, caret}) => (
  <span style={{whiteSpace: 'pre', fontSize: size, lineHeight: 1.1, color: pal.ink, letterSpacing: size * 0.01, ...fontOf('type')}}>
    {text.slice(0, n).split('').map((c, i) => <span key={i} style={{position: 'relative', top: rnd(seed + i, -0.022, 0.022) * size, opacity: rnd(seed + 'o' + i, 0.8, 1), textShadow: `${size * 0.022}px ${size * 0.03}px 0 ${pal.carbon}66`}}>{c}</span>)}
    {caret ? <span style={{display: 'inline-block', width: size * 0.42, height: size * 0.075, marginLeft: size * 0.08, background: pal.carbon, opacity: 0.8}} /> : null}
  </span>);

const FormFace: React.FC<{form: CrateForm; r: FRect; f: number; pal: Pal}> = ({form, r, f, pal}) => {
  const G = 26, cw = (r.w - G) / 2; let row = 0, col = 0; // the gutter between the columns lies on the seam
  const boxes = form.fields.map((q) => { if (q.wide && col) { row++; col = 0; } const b = {q, row, x: q.wide ? 0 : col * (cw + G), w: q.wide ? r.w : cw}; if (q.wide || col) { row++; col = 0; } else col = 1; return b; });
  const rows = row + (col ? 1 : 0), bh = (r.h - (rows - 1) * 16) / Math.max(1, rows), line = mixHex(pal.carbon, pal.paper, 0.12);
  return <div style={{position: 'absolute', left: r.x, top: r.y, width: r.w, height: r.h}}>
    {boxes.map(({q, row: rw, x, w}, i) => { const size = Math.min(58, bh * 0.36), n = q.typeAt == null ? 999 : Math.max(0, Math.floor((f - q.typeAt) / 2.2));
      return <div key={i} style={{position: 'absolute', left: x, top: rw * (bh + 16), width: w, height: bh, boxSizing: 'border-box', border: `3px solid ${line}`, background: `${mixHex(pal.paper, '#ffffff', 0.35)}99`}}>
        <div style={{position: 'absolute', left: 0, top: 0, right: 0, height: 38, background: `${pal.carbon}1f`, borderBottom: `1.5px solid ${line}88`, padding: '0 14px', fontSize: 25, lineHeight: '42px', letterSpacing: 1.5, color: pal.carbon, whiteSpace: 'pre', ...fontOf('type')}}>{q.label}</div>
        <div style={{position: 'absolute', left: 16, bottom: Math.max(6, (bh - 38 - size * 1.1) / 2 - 2)}}><Typed text={q.value} n={n} size={size} pal={pal} seed={q.label} /></div>
      </div>; })}
  </div>;
};

const Stamp: React.FC<{s: CrateStamp; f: number; pal: Pal; dy?: number}> = ({s, f, pal, dy = 0}) => {
  if (f < s.at) return null;
  const k = interpolate(f, [s.at, s.at + 4], [1.35, 1], {...CL, easing: Easing.in(Easing.quad)}), o = interpolate(f, [s.at, s.at + 4], [0.25, 0.86], CL), size = s.size || 58, c = s.colour || '#9C2F24';
  const w = s.text.length * size * 0.5 + 56, h = size * (s.sub ? 1.95 : 1.42);
  return <svg width={w} height={h} style={{position: 'absolute', left: s.x, top: s.y + dy, overflow: 'visible', opacity: o, transform: `rotate(${s.rotate ?? -8}deg) scale(${k})`}}>
    <defs><filter id="cr_ink" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.045 0.07" numOctaves={3} seed={7} result="n" /><feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -6 4.95" result="m" /><feComposite in="SourceGraphic" in2="m" operator="in" /></filter></defs>
    <g filter="url(#cr_ink)"><rect x={5} y={5} width={w - 10} height={h - 10} rx={12} fill="none" stroke={c} strokeWidth={7} /><rect x={15} y={15} width={w - 30} height={h - 30} rx={6} fill="none" stroke={c} strokeWidth={2} />
      <text x={w / 2} y={size * 1.06} fontSize={size} textAnchor="middle" fill={c} style={fontOf('anton')}>{s.text}</text>{s.sub ? <text x={w / 2} y={size * 1.52} fontSize={size * 0.36} textAnchor="middle" letterSpacing={2} fill={c} style={fontOf('type')}>{s.sub}</text> : null}</g>
  </svg>;
};

/** The slip in the docket. n = characters typed on the blank line. */
const Slip: React.FC<{form: CrateForm; n: number; typing: boolean; f: number; pal: Pal; glow: number}> = ({form, n, typing, pal, glow}) => { const b = form.blank, size = b.size || 60; return (
  <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: pal.paper}}><Fibre />
    <div style={{position: 'absolute', left: 30, right: 30, top: 24, height: 66, borderBottom: `4px solid ${pal.carbon}`, color: pal.carbon, fontSize: 54, lineHeight: '66px', letterSpacing: 3, whiteSpace: 'pre', ...fontOf('anton')}}>{form.title || 'CARGO NOTE'}</div>
    <div style={{position: 'absolute', left: 30, right: 30, top: 104, height: 162, boxSizing: 'border-box', border: `3px solid ${pal.carbon}`, background: mixHex(pal.paper, '#ffffff', 0.5)}}>
      <div style={{position: 'absolute', left: 16, top: 9, fontSize: 28, letterSpacing: 1.5, color: pal.carbon, whiteSpace: 'pre', ...fontOf('type')}}>{b.label}</div>
      <div style={{position: 'absolute', left: 16, right: 16, bottom: 22, height: 4, background: `repeating-linear-gradient(90deg, ${mixHex(pal.accent, '#5a3c06', 0.25)} 0 16px, transparent 16px 26px)`}} />
      {n === 0 ? <div style={{position: 'absolute', left: 16, width: size * 0.42, bottom: 32, height: size * 0.8, background: pal.accent, opacity: 0.12 + 0.38 * glow}} /> : null}
      <div style={{position: 'absolute', left: 18, bottom: 22 - size * 0.02}}><Typed text={b.value} n={n} size={size} pal={pal} seed="blank" caret={typing} /></div>
    </div>
    <div style={{position: 'absolute', left: 742, top: 110, height: 34, padding: '0 10px', fontSize: 24, lineHeight: '38px', background: `${pal.carbon}22`, color: pal.carbon, whiteSpace: 'pre', ...fontOf('type')}}>{form.illustration || 'Illustration'}</div>
    <Fibre o={0.3} />
  </div>); };

// ------------------------------------------------------------------------------------------------ checks
/** Stops a render early when the props cannot work. Called from calculateMetadata in Root.tsx. */
export const checkFoldCrate = (p: FoldCrateProps) => {
  if (p.layout === 'full') { checkFoldCrateFull(p as unknown as FullCrateProps); return; }
  const bad: string[] = [], L = p.layers || [], N = L.length, r = endingOf(p), rf = r?.frames ?? 54;
  if (N < 2) bad.push('at least two layers are needed (one pair of doors)');
  if (!p.form?.blank) bad.push('form.blank is missing');
  if (!r && !p.loop) bad.push('an ending is missing: give refold or loop');
  let prev = 0;
  L.forEach((q, i) => { const vids = q.layers.filter((l) => l.media?.type === 'video' || l.window?.media.type === 'video');
    if (vids.length > 2) bad.push(`layer ${i} has ${vids.length} clips; two is the most`);
    if (i === N - 1) { if (q.openAt != null) bad.push(`layer ${i} is the last one and has no doors: remove its openAt`); return; }
    if (q.openAt == null) { bad.push(`layer ${i} has no openAt`); return; }
    if (q.openAt < prev) bad.push(`layer ${i} opens at ${q.openAt}, before the doors in front of it have come to rest (frame ${prev})`);
    if (vids.some((l) => l.window?.media.type === 'video')) bad.push(`layer ${i}: a window on a layer with doors must hold a photo, not a clip`);
    if (vids.some((l) => l.media?.type === 'video' && !l.media.still)) bad.push(`layer ${i}: a clip on doors needs media.still, the picture shown while the doors move`);
    prev = q.openAt + (q.openFrames || 38) + 3; });
  if (r && N > 1) { const b = p.form?.blank, done = b ? b.typeAt + Math.ceil(b.value.length * (b.perChar || 2.4)) : 0;
    if (r.at < prev) bad.push(`refold starts before the last doors have come to rest (frame ${prev})`);
    if (r.at + rf !== p.durationInFrames) bad.push(`refold.at + refold.frames is ${r.at + rf}, but durationInFrames is ${p.durationInFrames}`);
    if (rf - 4 - (N - 2) * (r.stagger ?? 6) < 20) bad.push(`refold.frames ${rf} is too short for ${N - 1} pairs of doors`);
    if (b && b.typeAt < prev) bad.push(`the blank line starts typing at ${b.typeAt}, before the last doors are open (frame ${prev})`);
    if (done > r.at) bad.push(`the blank line is still typing at frame ${done}, after the refold has begun (frame ${r.at})`);
    const first = (L[0]?.layers || []).filter((l) => l.media?.type === 'video'); if (first.length > 1) bad.push('layer 0 may hold one clip only (it is shown on both doors while they shut)');
    first.forEach((l) => { const e = leadInFault(l.media, rf); if (e) bad.push(e); }); }
  if (p.loop && N > 1) { const b = p.form?.blank, D = p.durationInFrames, end = D - (p.loop.pushIn ?? 40), lead = D - (L[N - 2].openAt ?? 0);
    bad.push(...loopFaults(p.loop, D, {x: 30, y: 30, w: 980, h: 1410}, L[0].openAt ?? 0, prev, lead, !!r));
    if (b && b.typeAt < prev) bad.push(`the blank line starts typing at ${b.typeAt}, before the last doors are open (frame ${prev})`);
    if (b && b.typeAt + Math.ceil(b.value.length * (b.perChar || 2.4)) > end) bad.push(`the blank line is still typing when the camera starts to push in (frame ${end})`);
    if (p.stamp && p.stamp.at + 4 > end) bad.push(`the stamp lands at ${p.stamp.at}, after the camera has started to push in (frame ${end})`);
    const q = p.loop.fill; if (q?.media?.src && q.w > 0) { const v = loopView(q), box = {x: q.x, y: q.y, w: q.w, h: q.h};
      if (q.media.type === 'video' && !q.media.still) bad.push('the clip in loop.fill needs media.still, the picture shown while the doors of layer 0 move');
      const ly = L[0].latchY === undefined ? 960 : L[0].latchY; if (ly !== null && boxesMeet(v, {x: HALF - 95, y: ly - 60, w: 190, h: 120})) bad.push(`the latch of layer 0 (y ${ly}) lies in the part of loop.fill that fills the frame (x ${Math.round(v.x)}-${Math.round(v.x + v.w)}, y ${Math.round(v.y)}-${Math.round(v.y + v.h)}): move it with latchY, or latchY null`);
      ([[0, L[0]], [N - 1, L[N - 1]]] as [number, CrateLayer][]).forEach(([k, l]) => { const say = (what: string) => bad.push(`layer ${k}: ${what} lies on the opening picture. Put it beside the picture, or in loop.fill.lines`);
        l.layers.forEach((z, i) => { if (!z.region || typeof z.region !== 'object') bad.push(`layer ${k}: layers[${i}] needs a region {x, y, w, h} beside loop.fill (leave it out if the opening picture is all there is)`); else if (boxesMeet(z.region, box)) say(`layers[${i}]`); });
        if (l.form && boxesMeet(l.form === true ? FULL : l.form, box)) say('the form');
        if (l.sourceLine && boxesMeet({x: 0, y: (l.sourceLine.y ?? 1150) - 23, w: 64 + l.sourceLine.text.length * (l.sourceLine.size || 28) * 0.6, h: 46}, box)) say('sourceLine');
        if (l.counters?.length || l.paths?.length) bad.push(`layer ${k}: counters and paths cannot be used on the first and last layer with loop`);
        (l.lines || []).forEach((t) => { if (boxesMeet(lineBox(t), v)) say(`the line "${t.text}"`); });
        const s = p.stamp; if (s && s.layer === k && boxesMeet({x: s.x - 20, y: s.y - 40, w: s.text.length * (s.size || 58) * 0.5 + 96, h: (s.size || 58) * 2 + 80}, v)) say('the stamp'); }); } }
  if (bad.length) throw new Error('FoldCrate props: ' + bad.join('; '));
};

// ------------------------------------------------------------------------------------------------ the crate
/** layout 'full' = frame-filling doors behind a cargo shutter, in FoldCrateFull.tsx. Without it: the crate below, unchanged. */
export const FoldCrate: React.FC<FoldCrateProps> = (props) => (props.layout === 'full' ? <FoldCrateFull {...(props as unknown as FullCrateProps)} /> : <CrateBox {...props} />);
const CrateBox: React.FC<FoldCrateProps> = (props) => {
  const f = useCurrentFrame();
  const {layers: L, durationInFrames: D, seed = 'crate', form, stamp, loop, camera = {}, brand, background} = props, refold = endingOf(props);
  const pal: Pal = {...PAL, ...(props.palette || {})}, fonts = {line: 'type', big: 'anton', source: 'type', ...(props.fonts || {})}, N = L.length, P = N - 1;
  const RA = refold?.at ?? D, RF = refold?.frames ?? 54, ST = refold?.stagger ?? 6, closing = f >= RA, lf = closing ? f - D : f;
  const looks = useMemo(() => L.flatMap((_, i) => [foldLook(seed + i + 'l'), foldLook(seed + i + 'r')]), [L, seed]);
  const at = (k: number) => L[k].openAt ?? Infinity, of = (k: number) => L[k].openFrames || 38;
  const rLen = RF - 5 - Math.max(0, P - 1) * ST;
  // angle of every pair: [left, right]; the right door follows 3 frames behind
  const ang = Array.from({length: P}, (_, k) => [0, 1].map((s) => closing ? shutAngle(f, RA + (P - 1 - k) * ST + s * 2, rLen, restAngle(k)) : doorAngle(f, at(k) + s * 3, of(k), restAngle(k), looks[k * 2 + s])));
  const open = (k: number) => ang[k][0] > 0 || ang[k][1] > 0;
  const shown = L.map((_, k) => k === 0 || open(k - 1));

  // camera: pushes in slowly while a layer is read, draws back as doors swing, goes one layer deeper with each pair
  const push = camera.push ?? 0.03, dip = camera.dip ?? 0.075, drift = camera.drift ?? 7;
  let deep = 0, sc = 1, knock = 0;
  if (closing) { const u = interpolate(f, [RA, RA + RF - 4], [0, 1], {...CL, easing: Easing.inOut(Easing.quad)}); deep = P * (1 - u); sc = 1 + push * (1 - u) - (dip + 0.05) * Math.sin(Math.PI * u); knock = bump(f, D - 9, D - 1) * 0.5; }
  else { let start = 0; for (let k = 0; k <= P; k++) { const end = k < P ? at(k) : RA; if (f < start) break;
      if (f < end || k === P) { sc = 1 + push * interpolate(f, [k ? start + of(k - 1) : 0, end], [0, 1], CL); break; }
      const t0 = end, t1 = end + of(k); const u = interpolate(f, [t0 + 4, t1], [0, 1], {...CL, easing: Easing.bezier(0.3, 0, 0.15, 1)}); deep += u;
      if (f < t1) { sc = 1 + push * (1 - u) - dip * Math.sin(Math.PI * interpolate(f, [t0, t1], [0, 1], CL)); break; } start = end; }
    for (let k = 0; k < P; k++) knock += Math.exp(-Math.max(0, f - at(k) - of(k) * 0.7) / 3) * (f >= at(k) + of(k) * 0.7 ? Math.cos((f - at(k) - of(k) * 0.7) * 1.7) : 0); }
  const turns = Math.max(1, Math.round(D / 210)), w = (2 * Math.PI * f) / D, dx = Math.sin(w * turns) * drift + knock * 2.5, dy = Math.sin(w * turns * 2) * drift * 0.35 + knock * 2, yaw = Math.sin(w * turns) * (camera.yaw ?? 1.7);
  // loop: near the join the camera leaves all this and squares up to the opening picture, at the same place on layer 0 and on the last layer
  const fill = loop?.fill, U = loopAmount(f, D, loop), view = fill ? loopView(fill) : null, lead = P > 0 ? D - at(P - 1) : 0;

  const seam = (k: number) => (k === 0 && U > 0 && view && view.x < HALF + 8 && view.x + view.w > HALF - 8 ? interpolate(U, [0, 0.5], [1, 0], CL) : 1); // a seam across the filled frame would show a door
  const face = (k: number, moving: boolean) => {
    const back = k === 0 && closing, start = k === 0 ? 0 : at(k - 1), end = k < P ? at(k) : RA, p = fill && (k === 0 || k === P) ? {...L[k], lines: []} : back ? {...L[0], layers: L[0].layers.map((l) => (l.media ? {...l, media: leadIn(l.media, RF)} : l))} : L[k];
    const held = !back && (moving || closing), t = back ? lf : f, r = L[k].form === true ? FULL : L[k].form;
    const modes: VideoMode[] = p.layers.map((l) => (l.media?.type !== 'video' ? 'off' : held ? 'held' : 'live'));
    return <PanelFace p={p} index={k} f={t} land={k === 0 ? 0 : start + of(k - 1)} pal={{...pal, paper: tint(k)}} fonts={fonts} pictures modes={modes} holdAt={end - start} mediaStart={back ? RA : start} mediaClock={k === 0 ? lf : f - start} mediaLen={Math.max(30, end - start)}>
      {fill && (k === 0 || k === P) ? <><div style={{position: 'absolute', left: fill.x, top: fill.y, width: fill.w, height: fill.h}}>
        <LoopPicture q={fill} lf={k === 0 ? f : f - D} lead={lead} start={k === 0 ? 0 : D - lead} mode={k === 0 && moving ? 'held' : 'live'} pal={pal} fonts={fonts}><Fibre o={0.22} /></LoopPicture></div>
        {r ? <FormFace form={form} r={r} f={t} pal={pal} /> : null}{[true, false].map((sh) => (L[k].lines || []).map((l, i) => <PrintedLine key={i + String(sh)} l={l} f={t} pal={pal} fonts={fonts} shadeOnly={sh} />))}</>
        : r ? <><FormFace form={form} r={r} f={t} pal={pal} />{(L[k].lines || []).map((l, i) => <PrintedLine key={i} l={l} f={t} pal={pal} fonts={fonts} />)}</> : null}
      {stamp && stamp.layer === k ? <Stamp s={stamp} f={back ? -1 : f} pal={pal} /> : null}
      {k > 0 ? <Recess a={Math.min(90, (ang[k - 1][0] + ang[k - 1][1]) / 2)} /> : null}
      {k < P ? <div style={{position: 'absolute', left: HALF - 7, top: 0, width: 14, height: H, opacity: seam(k), background: 'linear-gradient(90deg, rgba(20,12,2,0), rgba(20,12,2,0.2) 38%, rgba(14,8,2,0.85) 47%, rgba(14,8,2,0.85) 53%, rgba(255,250,232,0.6) 58%, rgba(255,250,232,0) 82%)'}} /> : null}
    </PanelFace>;
  };
  // each deeper sheet is a little longer (lip) and carries an index tab: both go away with their doors
  const tint = (k: number) => (k % 2 ? mixHex(pal.paper, '#8fb4dc', 0.42) : pal.paper), lip = (k: number) => k * 25;
  const tabX = (k: number) => (k < P ? (k < 3 ? 40 + k * 148 : HALF + 24 + (k - 3) * 148) : 0);
  const lipAndTab = (k: number, x0: number, x1: number, unread: boolean, a = 0) => <>
    {lip(k) ? <div style={{position: 'absolute', left: 0, top: H - 1, width: x1 - x0, height: lip(k), background: `linear-gradient(180deg, rgba(20,12,2,0.55), rgba(20,12,2,0) 80%), ${tint(k)}`, boxShadow: `inset 0 -2px 0 rgba(255,252,240,0.7), 0 5px 8px rgba(0,0,0,0.5)`}} /> : null}
    {k < P && tabX(k) >= x0 && tabX(k) < x1 ? <div style={{position: 'absolute', left: tabX(k) - x0, top: -42, width: 126, height: 43, borderRadius: '10px 10px 0 0', background: `linear-gradient(180deg, ${mixHex(tint(k), '#ffffff', 0.3)}, ${tint(k)})`, boxShadow: '0 -3px 8px rgba(0,0,0,0.35), inset 0 2px 0 rgba(255,255,255,0.6)', textAlign: 'center', fontSize: 30, lineHeight: '48px', color: unread ? pal.carbon : pal.ink, whiteSpace: 'pre', ...fontOf('type')}}>{a < 90 ? L[k].tab ?? String(k + 1) : ''}</div> : null}
  </>;

  const layer = (k: number) => {
    const z = -k * DEP;
    if (!shown[k]) return <div key={k} style={{position: 'absolute', left: 0, top: 0, width: W, height: H, transform: `translateZ(${z}px)`}}>{lipAndTab(k, 0, W, true)}{k < P ? <div style={{position: 'absolute', left: HALF - 1.5, top: H, width: 3, height: lip(k), background: 'rgba(10,6,0,0.8)'}} /> : null}</div>;
    const moved = k < P && open(k);
    if (!moved) return <div key={k} style={{position: 'absolute', left: 0, top: 0, width: W, height: H, transformStyle: 'preserve-3d', transform: `translateZ(${z}px)`}}>
      <Slabs pal={pal} n={CARD} shadow={k === P ? 1 : 0} />{lipAndTab(k, 0, W, false)}
      <div style={{position: 'absolute', inset: 0}}>{face(k, false)}</div>
      {k < P && L[k].latchY !== null ? <div style={{position: 'absolute', inset: 0, transform: 'translateZ(3px)'}}><Latch y={L[k].latchY ?? 960} turn={closing ? 0 : interpolate(f, [at(k) - 7, at(k)], [0, 1], {...CL, easing: Easing.inOut(Easing.quad)})} brass={pal.accent} /></div> : null}
    </div>;
    return <React.Fragment key={k}>{[0, 1].map((s) => { const a = ang[k][s], side = s ? 1 : -1, x0 = s * HALF, up = (k * DEP + 8 * k + 2) * interpolate(a, [20, 110], [0, 1], CL); // lifted over the doors in front of it
      const shutTurn = closing ? interpolate(f, [D - 10, D - 4], [1, 0], CL) : 1;
      return <div key={s} style={{position: 'absolute', left: x0, top: 0, width: HALF, height: H, transformOrigin: s ? '100% 50%' : '0% 50%', transformStyle: 'preserve-3d', transform: `translateZ(${z + up}px) rotateY(${side * a}deg)`}}>
        {Array.from({length: CARD}, (_, i) => <div key={i} style={{position: 'absolute', inset: 0, background: mixHex(i % 2 ? pal.paperEdge : mixHex(pal.paperEdge, '#5d4c2c', 0.35), '#1a140a', 0.1 + 0.3 * sinD(a)), transform: `translateZ(${-i - 1}px)`}} />)}
        {lipAndTab(k, x0, x0 + HALF, false, a)}
        {a < 97 ? <div style={{position: 'absolute', inset: 0, overflow: 'hidden', backfaceVisibility: 'hidden'}}><div style={{position: 'absolute', left: -x0, top: 0, width: W, height: H}}>{face(k, true)}</div><DoorShade a={a} side={side} /></div> : null}
        <div style={{position: 'absolute', inset: 0, transform: `translateZ(${-CARD - 1}px) rotateY(180deg)`, backfaceVisibility: 'hidden'}}><CarbonBack pal={pal} seed={seed + k + s} a={a} side={side} /></div>
        {s && a < 97 && L[k].latchY !== null ? <div style={{position: 'absolute', left: -x0, top: 0, width: W, height: H, transform: 'translateZ(3px)', backfaceVisibility: 'hidden'}}><Latch y={L[k].latchY ?? 960} turn={k === 0 ? shutTurn : 1} brass={pal.accent} /></div> : null}
      </div>; })}</React.Fragment>;
  };

  // docket: the top slip takes the typing; as the crate shuts it is drawn out sideways and the clean copy under it is the first frame
  const b = form.blank, n = Math.max(0, Math.floor((f - b.typeAt) / (b.perChar || 2.4))), typing = f >= b.typeAt - 8 && n < b.value.length + 3;
  const pull = closing ? interpolate(f, [RA + 6, RA + RF - 12], [0, 1], {...CL, easing: Easing.bezier(0.6, 0, 0.7, 1)}) : 0, glow = 0.5 - 0.5 * Math.cos((2 * Math.PI * f * Math.max(1, Math.round(D / 45))) / D);
  const S = S0 * sc;
  let place = `translate3d(${dx + (W * (S0 - S)) / 2}px, ${dy + 300 * (S0 - S)}px, 0) scale(${S}) translateX(${HALF}px) rotateY(${yaw}deg) translateX(${-HALF}px) translateZ(${deep * DEP * 0.8}px)`;
  if (U > 0 && view) { const F = 1080 / view.w, s = Math.exp(Math.log(S) * (1 - U) + Math.log(F) * U), v = (s - S) / (F - S), mv = (a: number, b: number) => a + (b - a) * v; // a straight zoom about one point
    place = `translate3d(${mv(dx + (W * (S0 - S)) / 2, 540 - F * (view.x + view.w / 2) - LEFT)}px, ${mv(dy + 300 * (S0 - S), 960 - F * (view.y + view.h / 2) - TOP)}px, 0) scale(${s}) translateX(${HALF}px) rotateY(${yaw * (1 - U)}deg) translateX(${-HALF}px) translateZ(${deep * DEP * (0.8 + 0.2 * U)}px)`; }
  return <AbsoluteFill style={{background: '#0c0a06', overflow: 'hidden'}}>
    {background ? <Img src={file(background.src)} style={{position: 'absolute', left: -80 - dx * 2, top: -60, width: 1240, height: 2060, objectFit: 'cover', filter: `blur(${background.blur ?? 22}px) brightness(${1 - (background.dark ?? 0.5)}) saturate(0.9)`}} /> : null}
    <AbsoluteFill style={{background: 'radial-gradient(120% 80% at 50% 42%, rgba(0,0,0,0), rgba(0,0,0,0.42))'}} />
    <AbsoluteFill style={{perspective: 2400, perspectiveOrigin: '50% 40%'}}>
      <div style={{position: 'absolute', left: LEFT, top: TOP, width: W, height: H, transformStyle: 'preserve-3d', transformOrigin: '0 0', transform: place}}>
        {/* the box behind everything */}
        <div style={{position: 'absolute', left: -6, top: DK.top - 6, width: W + 12, height: H - DK.top + lip(P) + 14, transform: `translateZ(${-P * DEP - 12}px)`, background: mixHex(pal.paperEdge, '#2a1c08', 0.62), boxShadow: '0 40px 90px 20px rgba(0,0,0,0.75)'}} />
        {L.map((_, k) => k).reverse().map(layer)}
        {/* hinges on both outer edges */}
        {[150, 760, 1330].flatMap((y) => [0, 1].map((s) => <div key={y + '_' + s} style={{position: 'absolute', left: s ? W - 13 : -13, top: y, width: 26, height: 96, transform: `translateZ(${P * 8 + 10}px)`}}><Plate x={0} y={0} w={26} h={96} brass={pal.accent} right={!!s} /></div>))}
        <div style={{position: 'absolute', left: -8, top: DK.top, width: W + 16, height: DK.h, transformStyle: 'preserve-3d', transform: 'translateZ(6px)'}}>
          <Slabs pal={pal} n={9} shadow={0.7} />
          <div style={{position: 'absolute', inset: 0}}><Slip form={form} n={0} typing={false} f={f} pal={pal} glow={glow} /></div>
          {f >= b.typeAt && pull < 1 ? <div style={{position: 'absolute', inset: 0, transformOrigin: '100% 100%', transform: `translate3d(${pull * 1330}px, ${pull * 26}px, ${2 + 60 * Math.sin(Math.PI * Math.min(1, pull * 1.2)) }px) rotate(${pull * 5}deg)`, boxShadow: pull ? '0 16px 30px rgba(0,0,0,0.5)' : undefined}}>
            <Slip form={form} n={n} typing={typing && !closing} f={f} pal={pal} glow={0} />{stamp && stamp.layer == null ? <Stamp s={stamp} f={f} pal={pal} /> : null}</div> : null}
          {[0, 1].map((s) => <div key={s} style={{position: 'absolute', left: s ? W - 18 : -8, top: -8, width: 42, height: 42, transform: 'translateZ(3px)'}}><Plate x={0} y={0} w={42} h={42} brass={pal.accent} right={!!s} /></div>)}
        </div>
      </div>
    </AbsoluteFill>
    {brand?.show ? <div style={{position: 'absolute', left: brand.x ?? 48, top: brand.y ?? 296, opacity: brand.opacity ?? 0.5}}><MarkerMark size={brand.size ?? 92} flat /></div> : null}
    {props.debug ? <SafeGuide /> : null}
    <FoldAudio audio={props.audio} />
  </AbsoluteFill>;
};

/** Shadow of the box edge on a sheet that lies behind open doors. Full while they swing, on the bare margin once they rest. */
const Recess: React.FC<{a: number}> = ({a}) => { const k = 1 - a / 90, o = 0.42 + 0.4 * k, r = 28 + 420 * k; return <>
  <div style={{position: 'absolute', inset: 0, background: `rgba(8,5,1,${0.72 * k})`}} />
  <div style={{position: 'absolute', left: 0, top: 0, bottom: 0, width: r, background: `linear-gradient(90deg, rgba(14,8,1,${o}), rgba(14,8,1,0))`}} />
  <div style={{position: 'absolute', right: 0, top: 0, bottom: 0, width: r, background: `linear-gradient(270deg, rgba(14,8,1,${o}), rgba(14,8,1,0))`}} />
  <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 28 + 90 * k, background: `linear-gradient(180deg, rgba(14,8,1,${o}), rgba(14,8,1,0))`}} /></>; };
