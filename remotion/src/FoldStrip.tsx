// THE FOLD: one strip of paper that opens downward fold by fold, then folds shut to frame 0 so the Short loops.
// 1080 x 1920, 30 fps. Look and timing: docs/rules/03_EDITING_LANGUAGE.md. Guide: docs/FOLD_ENGINE.md.
//
// COORDINATES
//   panel px : 1040 x 1500, (0,0) = the panel's top left corner. At rest, screen x = panel x + 20 and screen y = panel y + 24
//              (the 4 degree tilt and the drift move that by a few px). The safe box (screen x 48-888, y 288-1248) is about
//              panel x 34-862, y 275-1215: keep everything to be read inside it.
//   strip px : as panel px, but y runs on down the strip: panel i starts at y = i * 1500 (used by `thread` and `camera`).
//   frames   : always frames of the whole Short, at 30 fps. File paths are relative to remotion/public.
//
// PROPS (* = needed)
//   durationInFrames*  must equal refold.at + refold.frames when there is a refold
//   seed               any word: changes the small differences between folds
//   background         {src, blur=26, dark=0.55}: a real photo of the place
//   palette            {paper, paperEdge, ink, accent, text}: text = default colour of lines printed on pictures
//   fonts              {line, big, source}: serif | serifItalic | anton | type | display, or any loaded CSS family
//   panels*[]          foldAt* (panel 0 is open at frame 0; its value is ignored), foldFrames=30 (26-40)
//     .margin          {top=30, side=30, bottom=60}: bare paper round the picture
//     .split           y of the paper gutter between an upper and a lower layer (default 700; the gutter is 56 px tall)
//     .layers*[]       {region: full | upper | lower | {x,y,w,h}, media?, drawing?, window?}
//        media         {type: video | image, src, trimBefore (30 fps frames), playbackRate, objectPosition, zoom: [from, to],
//                       still (picture used instead of the clip while it is held), grade (CSS filter)}
//        drawing       our own map or plan: {background, shapes: [{d, fill, stroke, width, dash, opacity}],
//                       labels: [{text, x, y, size, colour, font, rotate, align}]}, all in panel px
//        window        a flap cut in this layer that opens onto a photo: {x, y, w, h, at, frames=26, hinge: top | doors,
//                       openAngle=116, media}
//     .lines[]         {text*, at*, x*, y* (baseline), size=62, weight=600, colour, font, big, align, inkFrames=5, shade=0..1,
//                       rotate}. Inks in as a whole phrase and stays. shade = soft local darkening of the picture behind it
//     .sourceLine      {text*, at=landing, for (frames; leave out = stays), y, size=28}: typed on a paper tab that grows out of
//                       the left margin, or in the gutter of a split panel
//     .paths[]         {d*, from*, to*, stroke, width=7, fill, dash, opacity}: draws itself on, panel px
//     .counters[]      {from*, to*, at*, frames=30, x*, y*, size=150, colour, font, prefix, suffix, locale=en-IN, decimals, align,
//                       shade}. NB: a rolling number shows false values on the way; use a line where that matters
//     .light           {from*, to*, strength=0.5, angle=14}: a band of light crosses the panel
//   thread             {d* (strip px, running downward), keys*: [{frame, y | p}] (how far down the ink has got), stroke, width=9,
//                       mark: {d (strip px), from, frames, colour}}: one ink line down the whole strip
//   camera             {keys?: [{frame, y, scale?, rotateX?}], tilt=4, drift=5, refoldScale=0.78}. No keys = follow every fold
//   refold             {at*, frames=48, stagger=3, hideAt=140: a closing sheet is dropped at this angle; 100 keeps its edge from showing below}. If panel 0 opens with a clip, its trimBefore must be >= refold.frames x rate:
//                       during the refold the clip shows the source frames that lead up to frame 0
//   audio              {voice, voiceVolume=1, music, musicVolume: number | [{frame, volume}], sfx: [{src, at, volume}]}
//   brand              {show, x=48, y=296, size=92, opacity=0.5}
//   debug              true = draw the safe box
//
// REUSE for other folds: hinge(), refoldAngle(), foldLook(), Slabs, PanelBack, FaceShade, CreaseWear, CastShadow, FoldedStack,
// PanelFace, Media, PrintedLine and SafeGuide are exported and know nothing about the strip.
import React, {useMemo} from 'react';
import {AbsoluteFill, Audio, Easing, Freeze, Img, OffthreadVideo, Sequence, interpolate, random, staticFile, useCurrentFrame} from 'remotion';
import {getLength, getPointAtLength} from '@remotion/paths';
import {uCond, uDisplay, uSerif, uType} from './longformFonts';
import {MarkerMark} from './LongformBrand';

// ------------------------------------------------------------------------------------------------ types
export type FMedia = {type: 'video' | 'image'; src: string; trimBefore?: number; playbackRate?: number; objectPosition?: string; zoom?: [number, number]; still?: string; grade?: string};
export type FDrawing = {background?: string; shapes?: {d: string; fill?: string; stroke?: string; width?: number; dash?: string; opacity?: number}[];
  labels?: {text: string; x: number; y: number; size?: number; colour?: string; font?: string; rotate?: number; align?: 'left' | 'center' | 'right'}[]};
export type FWindow = {x: number; y: number; w: number; h: number; at: number; frames?: number; hinge?: 'top' | 'doors'; openAngle?: number; media: FMedia};
export type FRect = {x: number; y: number; w: number; h: number};
export type FLayer = {region?: 'full' | 'upper' | 'lower' | FRect; media?: FMedia; drawing?: FDrawing; window?: FWindow};
export type FLine = {text: string; at: number; x: number; y: number; size?: number; weight?: number; colour?: string; font?: string; big?: boolean; align?: 'left' | 'center' | 'right'; inkFrames?: number; shade?: number; rotate?: number};
export type FPath = {d: string; from: number; to: number; stroke?: string; width?: number; fill?: string; dash?: string; opacity?: number};
export type FCounter = {from: number; to: number; at: number; frames?: number; x: number; y: number; size?: number; colour?: string; font?: string; prefix?: string; suffix?: string; locale?: string; decimals?: number; align?: 'left' | 'center' | 'right'; shade?: number};
export type FPanel = {foldAt?: number; foldFrames?: number; margin?: {top?: number; side?: number; bottom?: number}; split?: number; layers: FLayer[]; lines?: FLine[];
  sourceLine?: {text: string; at?: number; for?: number; y?: number; size?: number}; paths?: FPath[]; counters?: FCounter[]; light?: {from: number; to: number; strength?: number; angle?: number}};
export type FPalette = {paper: string; paperEdge: string; ink: string; accent: string; text: string};
export type FoldStripProps = {
  durationInFrames: number; seed?: string; background?: {src: string; blur?: number; dark?: number}; palette?: Partial<FPalette>; fonts?: {line?: string; big?: string; source?: string};
  panels: FPanel[]; thread?: {d: string; keys: {frame: number; y?: number; p?: number}[]; stroke?: string; width?: number; mark?: {d: string; from: number; frames?: number; colour?: string}};
  camera?: {keys?: {frame: number; y: number; scale?: number; rotateX?: number}[]; tilt?: number; drift?: number; refoldScale?: number};
  refold?: {at: number; frames?: number; stagger?: number; hideAt?: number};
  audio?: {voice?: string; voiceVolume?: number; music?: string; musicVolume?: number | {frame: number; volume: number}[]; sfx?: {src: string; at: number; volume?: number}[]};
  brand?: {show?: boolean; x?: number; y?: number; size?: number; opacity?: number}; debug?: boolean;
};

// ------------------------------------------------------------------------------------------------ constants and small helpers
export const PW = 1040, PH = 1500, OX = 20, OY = 24, SLABS = 7, TUCK = 140, GUTTER = 56;
const PERSPECTIVE = 2400;
const CL = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
const PAL: FPalette = {paper: '#EFE9D8', paperEdge: '#C9BD9F', ink: '#1F2A1C', accent: '#5A3D9E', text: '#FFF8E8'};
const file = (p: string) => (/^(https?:|data:)/.test(p) ? p : staticFile(p));
const FONTS: Record<string, React.CSSProperties> = {serif: {fontFamily: uSerif}, serifItalic: {fontFamily: uSerif, fontStyle: 'italic'}, anton: {fontFamily: uCond}, type: {fontFamily: uType}, display: {fontFamily: uDisplay}};
export const fontOf = (n?: string, d = 'serif'): React.CSSProperties => FONTS[n || d] || {fontFamily: n};
const sinD = (a: number) => Math.sin((Math.max(0, Math.min(180, a)) * Math.PI) / 180);
const rnd = (k: string, a: number, b: number) => a + random(k) * (b - a);
const mix = (a: string, b: string, t: number) => { const h = (s: string) => [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16)); const x = h(a), y = h(b); return `rgb(${x.map((v, i) => Math.round(v + (y[i] - v) * t)).join(',')})`; };

// ------------------------------------------------------------------------------------------------ hinge
/** The small seeded differences of one fold: overshoot in degrees, sideways roll in degrees, moment of the slap. */
export const foldLook = (seed: string) => ({over: rnd(seed + 'o', 2.4, 4.8), back: rnd(seed + 'b', 0.8, 1.6), roll: rnd(seed + 'r', -0.8, 0.8), slap: rnd(seed + 's', 18.2, 19.8)});
export type FoldLook = ReturnType<typeof foldLook>;
/** Hinge angle in degrees: 140 = tucked behind, 0 = flat, below 0 = past flat. Tug, swing, overshoot, settle. */
export const hinge = (f: number, at: number, frames = 30, look: FoldLook = {over: 4, back: 1.2, roll: 0, slap: 19}) => {
  const t = ((f - at) * 30) / frames;
  if (t <= 0) return TUCK;
  if (t <= 2) return interpolate(t, [0, 2], [TUCK, 128], CL);
  if (t <= look.slap) return interpolate(t, [2, look.slap], [128, -look.over], {...CL, easing: Easing.bezier(0.3, 0, 0.42, 1)}); // the doc's 0.2 hurried through the part that is seen
  if (t <= 25) return interpolate(t, [look.slap, 25], [-look.over, look.back], {...CL, easing: Easing.inOut(Easing.quad)});
  return interpolate(t, [25, 30], [look.back, 0], {...CL, easing: Easing.inOut(Easing.quad)});
};
/** Closing: 0 to tucked, slow to lift and quick to land. */
export const refoldAngle = (f: number, at: number, frames: number) => interpolate(f, [at, at + frames], [0, TUCK], {...CL, easing: Easing.bezier(0.5, 0, 0.55, 1)});

// ------------------------------------------------------------------------------------------------ paper parts (reusable by any fold)
export const Fibre: React.FC<{o?: number; flip?: boolean}> = ({o = 1, flip}) => <Img src={staticFile('fold/paper_fibre.png')} style={{position: 'absolute', left: 0, top: 0, width: '100%', height: '100%', opacity: o, transform: flip ? 'scale(-1,1)' : undefined}} />;

/** Paper thickness: a stack of sheets 1 px apart in Z behind the face. The last one casts the shadow on what lies behind. */
export const Slabs: React.FC<{pal: FPalette; n?: number; shade?: number; shadow?: number}> = ({pal, n = SLABS, shade = 0, shadow = 1}) => <>{Array.from({length: n}, (_, k) => (
  <div key={k} style={{position: 'absolute', inset: 0, background: mix(k % 2 ? pal.paperEdge : mix2(pal.paperEdge), '#1a140a', 0.12 + shade * 0.5), transform: `translateZ(${-k - 1}px)`, boxShadow: k === n - 1 ? `0 26px 70px 6px rgba(0,0,0,${0.62 * shadow})` : undefined}} />))}</>;
const mix2 = (c: string) => { const m = mix(c, '#5d4c2c', 0.3).match(/\d+/g)!.map(Number); return '#' + m.map((v) => v.toString(16).padStart(2, '0')).join(''); };

/** The blank back of the sheet, seen while it folds away. Never a mirrored picture. */
export const PanelBack: React.FC<{pal: FPalette; n?: number; shade?: number}> = ({pal, n = SLABS, shade = 0}) => (
  <div style={{position: 'absolute', inset: 0, background: mix(pal.paper, '#8d7f60', 0.18), transform: `translateZ(${-n - 1}px) rotateY(180deg)`, backfaceVisibility: 'hidden', overflow: 'hidden'}}>
    <Fibre flip /><div style={{position: 'absolute', inset: 0, background: `linear-gradient(180deg, rgba(10,8,4,${0.18 + shade * 0.5}), rgba(10,8,4,${0.05 + shade * 0.3}))`}} />
  </div>);

/** Light on a turning sheet: dark near the hinge, a soft bend of light travelling over it, a glance as it comes flat. 0 when flat. */
export const FaceShade: React.FC<{angle: number}> = ({angle}) => {
  const s = sinD(angle); if (s < 0.002 && angle > -0.05) return null;
  const lit = angle > 90 ? 0.88 : 0.84 * Math.pow(s, 0.85);
  const bend = interpolate(angle, [0, 25, 70, 110], [0, 0.34, 0.22, 0], CL), at = interpolate(angle, [0, 80], [96, 34], CL);
  const over = Math.max(0, -angle) / 5;
  return <>
    <div style={{position: 'absolute', inset: 0, background: `linear-gradient(180deg, rgba(10,8,4,${lit}), rgba(10,8,4,${lit * 0.62}) 45%, rgba(10,8,4,${lit * 0.4}))`}} />
    <div style={{position: 'absolute', inset: 0, background: `linear-gradient(180deg, rgba(255,246,222,0) ${at - 34}%, rgba(255,246,222,${bend}) ${at}%, rgba(10,8,4,${bend * 0.7}) ${at + 16}%, rgba(10,8,4,0) ${at + 40}%)`}} />
    {over ? <div style={{position: 'absolute', inset: 0, background: `linear-gradient(0deg, rgba(255,248,228,${0.16 * over}), rgba(255,248,228,0) 60%)`}} /> : null}
  </>;
};

/** The crease on a sheet's hinge edge: bright worn line, dark falloff (kept to the bare margin once flat), scuffs. */
export const CreaseWear: React.FC<{angle: number; seed: string; reach?: number; w?: number}> = ({angle, seed, reach = 28, w = PW}) => {
  const s = sinD(angle); const h = reach + 150 * s;
  return <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: h, overflow: 'hidden'}}>
    <div style={{position: 'absolute', inset: 0, background: `linear-gradient(180deg, rgba(40,28,10,${0.34 + 0.3 * s}), rgba(40,28,10,${0.12 + 0.2 * s}) 40%, rgba(40,28,10,0))`}} />
    <svg width={w} height={26} style={{position: 'absolute', left: 0, top: 0}}>
      <rect x={0} y={0} width={w} height={2.2} fill={`rgba(255,251,238,${0.85 - 0.4 * s})`} />
      {Array.from({length: 54}, (_, k) => { const x = random(seed + 'x' + k) * w, l = 3 + random(seed + 'l' + k) * 24, y = 1 + random(seed + 'y' + k) * random(seed + 'z' + k) * 16;
        return <path key={k} d={`M ${x} ${y} q ${l / 2} ${random(seed + 'q' + k) * 4 - 1.5} ${l} ${random(seed + 'e' + k) * 3 - 1}`} stroke={`rgba(255,252,242,${0.16 + random(seed + 'a' + k) * 0.38})`} strokeWidth={0.6 + random(seed + 'w' + k) * 1.1} fill="none" strokeLinecap="round" />; })}
    </svg>
  </div>;
};

/** Shadow that the turning neighbour throws on this sheet, at its far edge. amount 0 = resting (margin only), 1 = mid-swing. */
export const CastShadow: React.FC<{amount: number; reach?: number}> = ({amount, reach = 54}) => (
  <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: reach + 300 * amount, background: `linear-gradient(0deg, rgba(14,9,2,${0.3 + 0.4 * amount}), rgba(14,9,2,${0.1 + 0.18 * amount}) 45%, rgba(14,9,2,0))`}} />);

/** The part that is still folded: `n` leaves behind the sheet, showing below its edge. out 0-1 = how far it shows, tug = degrees. */
export const FoldedStack: React.FC<{n: number; out: number; tug?: number; pal: FPalette; seed: string; w?: number}> = ({n, out, tug = 0, pal, seed, w = PW}) => {
  if (n <= 0 || out <= 0.01) return null;
  const leaf = 21, first = 30;
  return <div style={{position: 'absolute', left: 0, top: PH - 60, width: w, height: 60, transformOrigin: '50% 0%', transformStyle: 'preserve-3d', transform: `translateZ(${-SLABS - 3}px) translateY(${-(1 - out) * (first + leaf * n + 14)}px) translateY(${Math.max(-6, -tug * 1.1)}px) rotateX(${tug}deg)`}}>
    {Array.from({length: n}, (_, j) => { const k = n - 1 - j; // the deepest leaf hangs lowest and is drawn first
      const drop = first + k * leaf + rnd(seed + 'd' + k, -3, 3), l = rnd(seed + 'l' + k, 3, 16), r = rnd(seed + 'r' + k, 3, 16);
      return <div key={k} style={{position: 'absolute', left: l, right: r, top: 0, height: 60 + drop, transform: `translateZ(${-k * 5}px) rotate(${rnd(seed + 't' + k, -0.16, 0.16)}deg)`, borderRadius: '0 0 7px 7px',
        background: `linear-gradient(0deg, ${mix(pal.paperEdge, '#2a1d08', 0.5)} 0px, ${mix(pal.paper, '#ffffff', 0.35)} 3px, ${mix(pal.paper, pal.paperEdge, 0.25 + 0.4 * (k % 2))} 8px, ${mix(pal.paperEdge, '#3b2a10', 0.3)} 20px, ${mix(pal.paperEdge, '#1a1004', 0.62)} 34px)`,
        boxShadow: `0 ${k === n - 1 ? 22 : 5}px ${k === n - 1 ? 40 : 9}px rgba(0,0,0,${k === n - 1 ? 0.7 : 0.55})`}} />; })}
  </div>;
};

// ------------------------------------------------------------------------------------------------ what is printed on a sheet
export type VideoMode = 'live' | 'held' | 'off';
/** A clip or photo in a box. `clock` = frames since this medium started (may be negative on panel 0 during the refold). */
export const Media: React.FC<{m: FMedia; clock: number; len: number; mode?: VideoMode; holdClock?: number; startFrame?: number}> = ({m, clock, len, mode = 'live', holdClock = 0, startFrame = 0}) => {
  const [z0, z1] = m.zoom || [1.03, 1.08];
  const c = mode === 'held' ? holdClock : clock;
  const z = Math.max(1, z0 + ((z1 - z0) * Math.min(c, len)) / Math.max(1, len)); // runs on below 0, so it also meets itself at the loop
  const st: React.CSSProperties = {position: 'absolute', left: 0, top: 0, width: '100%', height: '100%', objectFit: 'cover', objectPosition: m.objectPosition || '50% 50%', transform: `scale(${z})`, transformOrigin: m.objectPosition || '50% 50%', filter: m.grade};
  if (m.type === 'image') return <Img src={file(m.src)} style={st} />;
  if (mode === 'off') return m.still ? <Img src={file(m.still)} style={st} /> : null;
  if (mode === 'held' && m.still) return <Img src={file(m.still)} style={st} />;
  const rate = m.playbackRate || 1, trim = m.trimBefore || 0;
  const vid = (extra: number) => <OffthreadVideo muted src={file(m.src)} trimBefore={Math.max(0, Math.round(trim + extra))} playbackRate={rate} style={st} />;
  if (mode === 'held') return <Freeze frame={Math.max(0, Math.round(holdClock))}>{vid(0)}</Freeze>;
  // clock < 0: the lead-in of the opening clip. The sequence starts where the refold starts.
  return <Sequence from={startFrame} layout="none">{vid(0)}</Sequence>;
};

const Ink: React.FC<{f: number; at: number; frames?: number; children: (o: number) => React.ReactNode}> = ({f, at, frames = 5, children}) => (at > 0 && f < at ? null : <>{children(at <= 0 ? 1 : interpolate(f, [at, at + frames], [0.15, 1], CL))}</>);
const Shade: React.FC<{o: number; size: number}> = ({o, size}) => <div style={{position: 'absolute', left: -size * 1.5, right: -size * 1.5, top: -size * 0.95, bottom: -size * 0.95, background: `radial-gradient(closest-side, rgba(10,8,4,${o}), rgba(10,8,4,${o * 0.72}) 48%, rgba(10,8,4,0))`}} />;
const anchorX = (al?: string) => (al === 'center' ? 'translateX(-50%)' : al === 'right' ? 'translateX(-100%)' : '');

/** One phrase printed on the paper: whole phrase, inks in, stays. */
export const PrintedLine: React.FC<{l: FLine; f: number; pal: FPalette; fonts: NonNullable<FoldStripProps['fonts']>; shadeOnly?: boolean}> = ({l, f, pal, fonts, shadeOnly}) => {
  const size = l.size || (l.big ? 160 : 62);
  return <Ink f={f} at={l.at} frames={l.inkFrames || 5}>{(o) => (
    <div style={{position: 'absolute', left: l.x, top: l.y - size * 1.0, transform: `${anchorX(l.align)} rotate(${l.rotate || 0}deg)`, whiteSpace: 'pre', lineHeight: 1.2, fontSize: size, fontWeight: l.weight || (l.big ? 400 : 600), ...fontOf(l.font, l.big ? fonts.big || 'anton' : fonts.line || 'serifItalic')}}>
      {shadeOnly ? (l.shade ? <Shade o={l.shade * o} size={size} /> : null) : null}
      <span style={{position: 'relative', color: l.colour || pal.text, opacity: shadeOnly ? 0 : o, filter: o < 1 ? `blur(${(1 - o) * 5}px)` : undefined}}>{l.text}</span>
    </div>)}</Ink>;
};

const Counter: React.FC<{c: FCounter; f: number; pal: FPalette; fonts: NonNullable<FoldStripProps['fonts']>}> = ({c, f, pal, fonts}) => {
  if (f < c.at) return null;
  const size = c.size || 150, d = c.decimals || 0;
  const v = interpolate(f, [c.at, c.at + (c.frames || 30)], [c.from, c.to], {...CL, easing: Easing.bezier(0.2, 0.6, 0.2, 1)});
  const show = (n: number) => `${c.prefix || ''}${Number(n.toFixed(d)).toLocaleString(c.locale || 'en-IN', {minimumFractionDigits: d, maximumFractionDigits: d})}${c.suffix || ''}`;
  const o = interpolate(f, [c.at, c.at + 5], [0.15, 1], CL);
  return <div style={{position: 'absolute', left: c.x, top: c.y - size, transform: anchorX(c.align), whiteSpace: 'pre', lineHeight: 1.2, fontSize: size, fontVariantNumeric: 'tabular-nums', ...fontOf(c.font, fonts.big || 'anton')}}>
    {c.shade ? <Shade o={c.shade * o} size={size} /> : null}<span style={{position: 'relative', color: c.colour || pal.text, opacity: o}}>{show(v)}</span></div>;
};

const DrawingBox: React.FC<{d: FDrawing; r: FRect; pal: FPalette}> = ({d, r, pal}) => (
  <svg width={r.w} height={r.h} viewBox={`${r.x} ${r.y} ${r.w} ${r.h}`} style={{position: 'absolute', left: 0, top: 0, background: d.background || pal.paper}}>
    {(d.shapes || []).map((s, i) => <path key={i} d={s.d} fill={s.fill || 'none'} stroke={s.stroke || 'none'} strokeWidth={s.width || 3} strokeDasharray={s.dash} opacity={s.opacity ?? 1} strokeLinejoin="round" strokeLinecap="round" />)}
    {(d.labels || []).map((l, i) => <text key={i} x={l.x} y={l.y} fontSize={l.size || 34} fill={l.colour || pal.ink} textAnchor={l.align === 'center' ? 'middle' : l.align === 'right' ? 'end' : 'start'} transform={l.rotate ? `rotate(${l.rotate} ${l.x} ${l.y})` : undefined} style={fontOf(l.font, 'serifItalic')}>{l.text}</text>)}
  </svg>);

/** A flap cut in the printed layer. It lifts toward the viewer and shows the photo under the paper. `skin` = the layer itself. */
export const PaperWindow: React.FC<{w: FWindow; r: FRect; f: number; pal: FPalette; skin: React.ReactNode}> = ({w, r, f, pal, skin}) => {
  if (f < w.at) return null;
  const n = w.frames || 26, end = w.openAngle || 116, t = ((f - w.at) * 26) / n;
  const a = t < 19 ? interpolate(t, [0, 3, 19], [0, 5, end + 5], {...CL, easing: Easing.bezier(0.4, 0, 0.25, 1)}) : interpolate(t, [19, 26], [end + 5, end], {...CL, easing: Easing.out(Easing.quad)});
  const open = Math.min(1, a / 90);
  const flap = (key: string, x: number, y: number, fw: number, fh: number, origin: string, rot: string) => (
    <div key={key} style={{position: 'absolute', left: x, top: y, width: fw, height: fh, transformOrigin: origin, transform: `perspective(1500px) ${rot}`, overflow: 'hidden', background: mix(pal.paper, '#8d7f60', 0.12)}}>
      {a < 90 ? <div style={{position: 'absolute', left: -x - (w.x - r.x), top: -y - (w.y - r.y), width: r.w, height: r.h}}>{skin}</div> : <Fibre />}
      <div style={{position: 'absolute', inset: 0, background: a < 90 ? `rgba(10,8,4,${0.5 * sinD(a)})` : w.hinge === 'doors' ? `rgba(60,42,14,${0.16 * sinD(a)})` : `linear-gradient(0deg, rgba(60,42,14,${0.34 * sinD(a)}), rgba(60,42,14,${0.08 * sinD(a)}))`}} />
      <div style={{position: 'absolute', inset: 0, boxShadow: `inset 0 0 0 1.5px rgba(255,251,238,0.7)`}} />
    </div>);
  return <div style={{position: 'absolute', left: w.x - r.x, top: w.y - r.y, width: w.w, height: w.h}}>
    <div style={{position: 'absolute', left: -26, right: -26, top: w.hinge === 'doors' ? -14 : Math.min(0, Math.cos((a * Math.PI) / 180)) * w.h * 0.95 - 10 * open, bottom: -26, background: `rgba(40,26,6,${0.42 * open})`, filter: 'blur(18px)'}} />
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#0d0b07'}}>
      <Media m={w.media} clock={f - w.at} len={150} />
      <div style={{position: 'absolute', inset: 0, background: `rgba(8,6,2,${0.62 * (1 - open)})`, boxShadow: 'inset 0 10px 22px 2px rgba(0,0,0,0.6), inset 0 0 0 2px rgba(60,44,20,0.7)'}} />
    </div>
    {w.hinge === 'doors'
      ? <>{flap('l', 0, 0, w.w / 2, w.h, '0% 50%', `rotateY(${-a}deg)`)}{flap('r', w.w / 2, 0, w.w / 2, w.h, '100% 50%', `rotateY(${a}deg)`)}</>
      : flap('t', 0, 0, w.w, w.h, '50% 0%', `rotateX(${a}deg)`)}
  </div>;
};

const Draw: React.FC<{d: string; p: number; stroke: string; width: number; o?: number}> = ({d, p, stroke, width, o = 1}) => (p <= 0.0005 ? null : <path d={d} pathLength={1} fill="none" stroke={stroke} strokeWidth={width} strokeDasharray="1 1" strokeDashoffset={1 - Math.min(1, p)} strokeLinecap="round" strokeLinejoin="round" opacity={o} />);

const LightBand: React.FC<{l: NonNullable<FPanel['light']>; f: number}> = ({l, f}) => {
  if (f < l.from || f > l.to) return null;
  const x = interpolate(f, [l.from, l.to], [-60, 160], {...CL, easing: Easing.inOut(Easing.sin)}), s = l.strength ?? 0.5, g = l.angle ?? 14;
  const e = Math.min(1, (f - l.from) / 8, (l.to - f) / 8);
  return <div style={{position: 'absolute', inset: 0, opacity: e, background: `linear-gradient(${90 + g}deg, rgba(20,12,0,${0.35 * s}) ${x - 60}%, rgba(255,226,160,0) ${x - 26}%, rgba(255,232,176,${s}) ${x - 6}%, rgba(255,232,176,${s}) ${x + 6}%, rgba(255,226,160,0) ${x + 26}%, rgba(20,12,0,${0.35 * s}) ${x + 60}%)`}} />;
};

export type ThreadState = {d: string; p: number; stroke: string; width: number; mark?: {d: string; p: number; colour: string}};
/** The printed side of one sheet: paper, pictures, drawing, text, thread. Flat, so it may clip. Shading is added by the caller. */
export const PanelFace: React.FC<{p: FPanel; index: number; f: number; land: number; pal: FPalette; fonts: NonNullable<FoldStripProps['fonts']>; pictures: boolean; modes: VideoMode[]; holdAt: number; mediaStart: number; mediaClock: number; mediaLen: number; thread?: ThreadState; children?: React.ReactNode}> =
  ({p, index, f, land, pal, fonts, pictures, modes, holdAt, mediaStart, mediaClock, mediaLen, thread, children}) => {
    const mg = {top: 30, side: 30, bottom: 60, ...(p.margin || {})}, split = p.split ?? 700;
    const rect = (r: FLayer['region']): FRect => {
      if (r && typeof r === 'object') return r;
      const x = mg.side, w = PW - 2 * mg.side;
      if (r === 'upper') return {x, y: mg.top, w, h: split - GUTTER / 2 - mg.top};
      if (r === 'lower') return {x, y: split + GUTTER / 2, w, h: PH - mg.bottom - split - GUTTER / 2};
      return {x, y: mg.top, w, h: PH - mg.top - mg.bottom};
    };
    const halves = p.layers.some((l) => l.region === 'upper' || l.region === 'lower');
    const s = p.sourceLine; let source: React.ReactNode = null;
    if (s) {
      const at = s.at ?? land, y = s.y ?? (halves ? split : 1150), size = s.size || 28;
      const o = Math.min(1, s.for ? interpolate(f, [at + s.for, at + s.for + 8], [1, 0], CL) : 1);
      const typed = at <= 0 ? s.text.length : Math.max(0, Math.floor((f - at) * 1.6));
      const inGutter = halves && s.y == null;
      if (o > 0 && (at <= 0 || f >= at)) source = <div style={{position: 'absolute', left: 0, top: y - 23, height: 46, whiteSpace: 'pre', padding: '0 20px 0 44px', opacity: inGutter ? 1 : o, overflow: 'hidden', clipPath: inGutter ? undefined : 'polygon(0 0, 99.4% 2%, 100% 34%, 99.2% 61%, 99.8% 97%, 0 100%)', background: inGutter ? undefined : pal.paper, fontSize: size, lineHeight: '50px', color: pal.ink, ...fontOf(fonts.source, 'type')}}>
        <span style={{position: 'relative', opacity: o}}>{s.text.slice(0, typed)}</span></div>;
    }
    return <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: pal.paper}}>
      <Fibre />
      {pictures ? <>
        {p.layers.map((l, i) => { const r = rect(l.region); const skin = l.drawing ? <><DrawingBox d={l.drawing} r={r} pal={pal} /><Fibre o={0.8} /></> : l.media ? <Media m={l.media} clock={mediaClock} len={mediaLen} mode={modes[i]} holdClock={holdAt} startFrame={mediaStart} /> : null;
          return <div key={i} style={{position: 'absolute', left: r.x, top: r.y, width: r.w, height: r.h, overflow: 'hidden', background: '#17130c'}}>
            {skin}{l.window ? <PaperWindow w={l.window} r={r} f={f} pal={pal} skin={skin} /> : null}
            <div style={{position: 'absolute', inset: 0, boxShadow: 'inset 0 0 0 1.5px rgba(30,20,6,0.35)'}} />
          </div>; })}
        {p.light ? <LightBand l={p.light} f={f} /> : null}
        {(p.lines || []).map((l, i) => <PrintedLine key={'s' + i} l={l} f={f} pal={pal} fonts={fonts} shadeOnly />)}
        <svg width={PW} height={PH} style={{position: 'absolute', left: 0, top: 0}}>
          {(p.paths || []).map((q, i) => { const k = interpolate(f, [q.from, q.to], [0, 1], {...CL, easing: Easing.bezier(0.45, 0, 0.3, 1)}); if (f < q.from) return null;
            return <g key={i} opacity={q.opacity ?? 1}>{q.fill ? <path d={q.d} fill={q.fill} opacity={Math.max(0, k * 2 - 1)} /> : null}
              {q.dash ? <><mask id={`m${index}_${i}`} maskUnits="userSpaceOnUse" x={0} y={0} width={PW} height={PH}><Draw d={q.d} p={k} stroke="#fff" width={(q.width || 7) * 2} /></mask><path d={q.d} fill="none" stroke={q.stroke || pal.accent} strokeWidth={q.width || 7} strokeDasharray={q.dash} mask={`url(#m${index}_${i})`} /></>
                : <Draw d={q.d} p={k} stroke={q.stroke || pal.accent} width={q.width || 7} />}</g>; })}
        </svg>
        {source}
      </> : null}
      {thread ? <svg width={PW} height={PH} viewBox={`0 ${index * PH} ${PW} ${PH}`} style={{position: 'absolute', left: 0, top: 0}}>
        <g transform="translate(2 4)"><Draw d={thread.d} p={thread.p} stroke="rgba(15,8,0,0.3)" width={thread.width + 1} /></g>
        <Draw d={thread.d} p={thread.p} stroke={pal.paper} width={thread.width + 6} o={0.8} />
        <Draw d={thread.d} p={thread.p} stroke={thread.stroke} width={thread.width} />
        <g transform="translate(-1.4 0)"><Draw d={thread.d} p={thread.p} stroke="#ffffff" width={1.6} o={0.2} /></g>
        {thread.mark && thread.mark.p > 0 ? <path d={thread.mark.d} fill={thread.mark.colour} stroke={thread.mark.colour} strokeWidth={8 * thread.mark.p} strokeLinejoin="round" opacity={Math.min(1, thread.mark.p * 1.4) * 0.95} /> : null}
      </svg> : null}
      {pictures ? <>
        {(p.counters || []).map((c, i) => <Counter key={i} c={c} f={f} pal={pal} fonts={fonts} />)}
        {(p.lines || []).map((l, i) => <PrintedLine key={i} l={l} f={f} pal={pal} fonts={fonts} />)}
      </> : null}
      <Fibre o={0.22} />
      {children}
    </div>;
  };

export const SafeGuide: React.FC = () => <AbsoluteFill>
  <div style={{position: 'absolute', left: 48, top: 288, width: 840, height: 960, boxSizing: 'border-box', border: '3px dashed #ff2d55'}} />
  <div style={{position: 'absolute', left: 56, top: 292, font: '22px monospace', color: '#ff2d55', background: 'rgba(255,255,255,0.8)'}}>safe 48-888 x 288-1248</div>
</AbsoluteFill>;

// ------------------------------------------------------------------------------------------------ the strip
/** Stops a render early when the props cannot work. Called from calculateMetadata in Root.tsx. */
export const checkFoldStrip = (p: FoldStripProps) => {
  const bad: string[] = [], r = p.refold, rf = r?.frames ?? 48;
  p.panels.forEach((q, i) => { if (!i) return; if (q.foldAt == null) bad.push(`panel ${i} has no foldAt`);
    const prev = i > 1 ? (p.panels[i - 1].foldAt || 0) + (p.panels[i - 1].foldFrames || 30) : 0; if ((q.foldAt || 0) < prev) bad.push(`panel ${i} starts to fold before panel ${i - 1} has landed (frame ${prev})`); });
  if (r) {
    const last = p.panels[p.panels.length - 1], land = p.panels.length > 1 ? (last.foldAt || 0) + (last.foldFrames || 30) : 0;
    if (r.at < land) bad.push(`refold starts before the last panel has landed (frame ${land})`);
    if (r.at + rf !== p.durationInFrames) bad.push(`refold.at + refold.frames is ${r.at + rf}, but durationInFrames is ${p.durationInFrames}`);
    p.panels[0]?.layers.forEach((l) => { const m = l.media; if (m?.type === 'video' && (m.trimBefore || 0) < Math.ceil(rf * (m.playbackRate || 1))) bad.push(`the opening clip needs trimBefore of ${Math.ceil(rf * (m.playbackRate || 1))} or more, so that the refold can lead into frame 0`); });
  }
  if (bad.length) throw new Error('FoldStrip props: ' + bad.join('; '));
};

export const FoldStrip: React.FC<FoldStripProps> = (props) => {
  const f = useCurrentFrame();
  const {panels, durationInFrames: D, seed = 'fold', refold, thread, camera = {}, audio, brand, background} = props;
  const pal = {...PAL, ...(props.palette || {})}, fonts = props.fonts || {}, N = panels.length;
  const RA = refold ? refold.at : Infinity, RF = refold?.frames ?? 48, ST = refold?.stagger ?? 3;
  const closing = f >= RA, lf = closing ? f - D : f; // lf = panel 0's own clock: it runs up to 0 while the strip closes
  const at = (i: number) => (i === 0 ? 0 : panels[i].foldAt || 0), ff = (i: number) => panels[i].foldFrames || 30, land = (i: number) => (i === 0 ? 0 : at(i) + ff(i));
  const looks = useMemo(() => panels.map((_, i) => foldLook(seed + i)), [panels, seed]);

  // hinge angle of every panel. Closing: the inner (last) panel goes first, ST frames apart; all shut 4 frames before the end
  const rLen = Math.max(12, RF - 4 - Math.max(0, N - 2) * ST);
  const ang = panels.map((_, i) => (i === 0 ? 0 : closing ? refoldAngle(f, RA + (N - 1 - i) * ST, rLen) : hinge(f, at(i), ff(i), looks[i])));
  const mounted = panels.map((_, i) => i === 0 || (closing ? ang[i] < Math.min(refold?.hideAt ?? TUCK, TUCK - 0.01) && ang.slice(1, i + 1).reduce((x, y) => x + y, 0) < 172 : f > at(i)));
  // (a coil turned past half a circle lies behind the strip; drawn further it would cut through panel 0)

  // where each panel's top edge is (side view), so that the camera can stay with the paper while it curls up
  const tops: {y: number; z: number}[] = []; { let y = 0, z = 0, a = 0; for (let i = 0; i < N; i++) { a += ang[i]; tops.push({y, z}); y += PH * Math.cos((a * Math.PI) / 180); z -= PH * Math.sin((a * Math.PI) / 180); } }

  // camera
  const tilt0 = camera.tilt ?? 4, drift = camera.drift ?? 5;
  let cy = 0, cz = 0, sc = 1, tilt = tilt0;
  if (closing) {
    const k = interpolate(f, [RA + 1, RA + RF - 5], [N - 1, 0], {...CL, easing: Easing.bezier(0.42, 0, 0.3, 1)}), i = Math.min(N - 1, Math.floor(k)), u = k - i, a = tops[i], b = tops[Math.min(N - 1, i + 1)];
    cy = a.y + (b.y - a.y) * u; cz = a.z + (b.z - a.z) * u;
    const q = Math.sin(Math.PI * interpolate(f, [RA, RA + RF - 4], [0, 1], CL)); sc = 1 - (1 - (camera.refoldScale ?? 0.78)) * q; tilt = tilt0 + 5 * q;
  } else if (camera.keys?.length) {
    const K = camera.keys; const g = (h: (k: (typeof K)[0]) => number) => (K.length === 1 ? h(K[0]) : interpolate(f, K.map((k) => k.frame), K.map(h), {...CL, easing: Easing.bezier(0.3, 0, 0.15, 1)}));
    cy = g((k) => k.y); sc = g((k) => k.scale ?? 1); tilt = g((k) => k.rotateX ?? tilt0);
  } else {
    for (let i = 1; i < N; i++) { const u = interpolate(f, [at(i) + 4, land(i)], [0, 1], {...CL, easing: Easing.bezier(0.3, 0, 0.15, 1)}); cy += PH * u;
      const q = Math.sin(Math.PI * interpolate(f, [at(i) + 2, land(i)], [0, 1], CL)); sc -= 0.035 * q; tilt += 2.2 * q; }
  }
  const turns = Math.max(1, Math.round(D / 190)), w = (2 * Math.PI * f) / D; // whole turns, so the drift also closes the loop
  const dx = Math.sin(w * turns) * drift, dy = Math.sin(w * turns * 2) * drift * 0.8, yaw = Math.sin(w * turns) * 0.7;

  // still-folded part: gone behind the sheet as soon as the next leaf is pulled out, back when that leaf is shut
  const out = panels.map((_, i) => (i === N - 1 ? 0 : closing ? interpolate(ang[i + 1], [92, TUCK - 2], [0, 1], CL) : interpolate(f, [at(i + 1) + 1, at(i + 1) + 8], [1, 0], {...CL, easing: Easing.in(Easing.quad)})));
  const bump = (t: number, a: number, b: number) => (t <= a || t >= b ? 0 : Math.sin((Math.PI * (t - a)) / (b - a)));
  const tug = (i: number) => (i === 0 && lf >= 0 ? -13 * bump(lf, 0, 15) + 4 * bump(lf, 15, 24) : 0) - (i + 1 < N && !closing ? 10 * bump(f, at(i + 1) - 7, at(i + 1) + 11) : 0) + (i > 0 && !closing ? 6 * bump(f, land(i) - 6, land(i) + 6) : 0);

  // pictures: only panels in view keep them, and at most two clips are mounted, the panel nearest the camera first
  const inView = (i: number) => mounted[i] && ang[i] < 100 && (closing ? Math.abs(tops[i].y - cy) < 1950 && !(i > 0 && ang.slice(1, i + 1).reduce((a, b) => a + b, 0) > 95) : i + 1 >= N || f < land(i + 1)) ;
  const near = panels.map((_, i) => i).filter(inView).sort((a, b) => Math.abs(tops[a].y - cy) - Math.abs(tops[b].y - cy));
  let budget = 2; const modes: VideoMode[][] = panels.map((q) => q.layers.map(() => 'off'));
  near.forEach((i) => panels[i].layers.forEach((l, j) => { if (l.media?.type !== 'video') return; const held = closing && i > 0; if (held && l.media.still) { modes[i][j] = 'held'; return; } if (budget > 0) { modes[i][j] = held ? 'held' : 'live'; budget--; } }));

  // thread: its tip follows the keys; while the strip closes the ink runs back up to where it was at frame 0
  const curve = useMemo(() => { if (!thread) return null; const L = getLength(thread.d); return Array.from({length: 241}, (_, k) => getPointAtLength(thread.d, (L * k) / 240).y); }, [thread]);
  let ts: ThreadState | undefined;
  if (thread && curve) {
    const pOf = (k: {y?: number; p?: number}) => { if (k.p != null) return k.p; const j = curve.findIndex((y) => y >= (k.y || 0)); return j < 0 ? 1 : j === 0 ? 0 : (j - 1 + ((k.y || 0) - curve[j - 1]) / Math.max(0.001, curve[j] - curve[j - 1])) / 240; };
    const K = thread.keys, run = (x: number) => (K.length === 1 ? pOf(K[0]) : interpolate(x, K.map((k) => k.frame), K.map(pOf), CL));
    const p = closing ? interpolate(f, [RA + 2, RA + RF - 10], [run(RA), run(0)], {...CL, easing: Easing.inOut(Easing.quad)}) : run(f);
    const m = thread.mark;
    ts = {d: thread.d, p, stroke: thread.stroke || pal.accent, width: thread.width || 9, mark: m ? {d: m.d, colour: m.colour || thread.stroke || pal.accent, p: f < m.from ? 0 : closing ? interpolate(f, [RA, RA + 8], [1, 0], CL) : interpolate(f, [m.from, m.from + (m.frames || 10)], [0, 1], {...CL, easing: Easing.out(Easing.quad)})} : undefined};
  }

  const panel = (i: number): React.ReactNode => {
    if (i >= N || !mounted[i]) return null;
    const a = ang[i], next = i + 1 < N && mounted[i + 1] ? ang[i + 1] : null;
    const contact = next == null ? 0 : next > 90 ? Math.max(0, Math.min(1, (TUCK - next) / 50)) : sinD(next);
    const seen = i === 0 || near.includes(i) || Math.abs(tops[i].y - cy) < 2300, end = i + 1 < N ? land(i + 1) : RA === Infinity ? D : RA;
    const start = i === 0 ? 0 : at(i), rollNow = looks[i].roll * sinD(a);
    const first = i === 0;
    return <div style={{position: 'absolute', left: 0, top: first ? 0 : PH - 0.5, width: PW, height: PH, transformOrigin: '50% 0%', transformStyle: 'preserve-3d', transform: `rotateX(${-a}deg) rotateZ(${first ? 0 : rollNow}deg)`}}>
      {seen ? <>
        <Slabs pal={pal} shade={sinD(a)} />
        {closing ? <PanelBack pal={pal} shade={sinD(a)} /> : null}
        <div style={{position: 'absolute', inset: 0, transform: 'translateZ(0px)', backfaceVisibility: 'hidden'}}>
          <PanelFace p={first && closing ? openingMedia(panels[0], RF) : panels[i]} index={i} f={first ? lf : f} land={land(i)} pal={pal} fonts={fonts} pictures={near.includes(i)} modes={modes[i]} holdAt={Math.max(0, end - start)}
            mediaStart={first && closing ? RA : start} mediaClock={first ? lf : f - start} mediaLen={Math.max(30, end - start)} thread={ts}>
            <FaceShade angle={a} />
            {first ? null : <CreaseWear angle={a} seed={seed + 'c' + i} />}
            {i + 1 < N ? <CastShadow amount={contact} /> : null}
          </PanelFace>
        </div>
        <FoldedStack n={N - 1 - i} out={out[i]} tug={tug(i)} pal={pal} seed={seed + 'k' + i} />
      </> : null}
      {panel(i + 1)}
    </div>;
  };

  const bgY = interpolate(cy, [0, Math.max(1, (N - 1) * PH)], [0, -150], CL);
  const mv = audio?.musicVolume;
  return <AbsoluteFill style={{background: '#0c0a06', overflow: 'hidden'}}>
    {background ? <Img src={file(background.src)} style={{position: 'absolute', left: -80, top: -60, width: 1240, height: 2190, objectFit: 'cover', filter: `blur(${background.blur ?? 26}px) brightness(${1 - (background.dark ?? 0.55)}) saturate(0.85)`, transform: `translateY(${bgY}px)`}} /> : null}
    <AbsoluteFill style={{background: 'radial-gradient(120% 80% at 50% 38%, rgba(0,0,0,0), rgba(0,0,0,0.55))'}} />
    <AbsoluteFill style={{perspective: PERSPECTIVE, perspectiveOrigin: '50% 40%'}}>
      <div style={{position: 'absolute', left: OX, top: OY, width: PW, height: PH, transformStyle: 'preserve-3d', transformOrigin: '50% 760px', transform: `translate3d(${dx}px, ${dy}px, 0) scale(${sc}) rotateX(${tilt}deg) rotateY(${yaw}deg)`}}>
        <div style={{position: 'absolute', inset: 0, transformStyle: 'preserve-3d', transform: `translate3d(0, ${-cy}px, ${-cz}px)`}}>{panel(0)}</div>
      </div>
    </AbsoluteFill>
    {brand?.show ? <div style={{position: 'absolute', left: brand.x ?? 48, top: brand.y ?? 296, opacity: brand.opacity ?? 0.5}}><MarkerMark size={brand.size ?? 92} flat /></div> : null}
    {props.debug ? <SafeGuide /> : null}
    {audio?.voice ? <Audio src={file(audio.voice)} volume={audio.voiceVolume ?? 1} /> : null}
    {audio?.music ? <Audio src={file(audio.music)} volume={(x) => (Array.isArray(mv) ? (mv.length === 1 ? mv[0].volume : interpolate(x, mv.map((k) => k.frame), mv.map((k) => k.volume), CL)) : mv ?? 0.12)} /> : null}
    {(audio?.sfx || []).map((s, i) => <Sequence key={i} from={s.at} layout="none"><Audio src={file(s.src)} volume={s.volume ?? 0.5} /></Sequence>)}
  </AbsoluteFill>;
};

/** Panel 0 while the strip closes: the same clip, started early enough that its next frame is frame 0. */
const openingMedia = (p: FPanel, frames: number): FPanel => ({...p, layers: p.layers.map((l) => (l.media?.type === 'video' ? {...l, media: {...l.media, trimBefore: (l.media.trimBefore || 0) - frames * (l.media.playbackRate || 1)}} : l))});
