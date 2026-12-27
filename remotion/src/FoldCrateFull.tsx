// FoldCrate, layout "full": every picture fills the 9:16 frame and is itself a door. Guide: docs/FOLD_ENGINE.md, "FoldCrate full".
//
// All positions are SCREEN px (1080 x 1920). Words belong in x 48-888, y 470-1500 (the slip takes y 288-460).
// Order in depth: shutter (front) > slip > page 0 > page 1 > ... Each page is taken away by its `exit`, which shows the next page.
//
// PROPS (* = needed)
//   layout*            'full'
//   durationInFrames*, seed, palette, fonts, audio, debug: as FoldCrate
//   shutter*           the opening and closing shot: a cargo shutter with a huge blank form on it
//     title, label*, line* (one short printed line), fields [{label, value}], note, account
//     openAt*          frame at which it runs up (before that it is already creeping up: it is ajar at frame 0)
//     closeAt*         frame at which it comes down over the last page. Shut CLOSE frames later, ajar again AJAR frames before the end
//     The line is printed only once the shutter is shut, so it is never seen together with a filled-in slip.
//   slip*              {label, value, typeAt, perChar=2.2, account, note='Our illustration'}: the small header, always there, with the credit for the account
//   pages*[]           {media*, exitAt* (not on the last), exit: doors | side | hatch | shutter, exitFrames=26, insets, lines, paths, scrim (0-1), band, credit}
//     band             {y, h, o=0.7}: a soft dark band behind the words, for a busy picture
//     media            {type, src, trimBefore (30 fps frames), playbackRate, objectPosition, zoom, pan, grade, hold: [[from, to], ...]}
//                       hold = frames of the Short during which a clip stands still; push = how much the camera moves in meanwhile (0.12). pan = [x, y] px travelled over the page
//     insets[]         {media, x, y, w, h, at, until, from: left | right | bottom, rotate}: a print that lands on the page (and leaves the same way)
//     lines[]          as FoldStrip lines, plus until (frame at which it goes)
//     credit           {text (use \n for two rows), y=1452, size=24}: picture credit
import React from 'react';
import {AbsoluteFill, Easing, Freeze, Img, OffthreadVideo, interpolate, random, useCurrentFrame} from 'remotion';
import {Fibre, PrintedLine, SafeGuide, fontOf} from './FoldStrip';
import type {FLine, FMedia, FPalette, FPath, FoldStripProps} from './FoldStrip';
import {DoorShade, Typed} from './FoldCrate';
import {CL, FoldAudio, bump, file, mixHex, rnd, sinD} from './FoldParts';

export type FullMedia = FMedia & {hold?: [number, number][]; push?: number; pan?: [number, number]};
export type FullInset = {media: FullMedia; x: number; y: number; w: number; h: number; at: number; until?: number; from?: 'left' | 'right' | 'bottom'; rotate?: number};
export type FullPage = {media: FullMedia; exitAt?: number; exit?: 'doors' | 'side' | 'hatch' | 'shutter'; exitFrames?: number; insets?: FullInset[]; lines?: (FLine & {until?: number})[]; paths?: FPath[]; scrim?: number; band?: {y: number; h: number; o?: number}; credit?: {text: string; y?: number; size?: number}};
export type FullCrateProps = {layout: 'full'; durationInFrames: number; seed?: string; palette?: Partial<FPalette & {carbon: string; metal: string}>; fonts?: FoldStripProps['fonts']; pages: FullPage[];
  shutter: {title?: string; label: string; line: string; fields?: {label: string; value: string}[]; note?: string; account?: string; openAt: number; closeAt: number};
  slip: {label: string; value: string; typeAt: number; perChar?: number; account: string; note?: string}; audio?: FoldStripProps['audio']; debug?: boolean};

const W = 1080, H = 1920, HALF = W / 2, CLOSE = 24, AJAR = 12, GONE = 2060;
const PAL = {paper: '#EDE6D0', paperEdge: '#C7B88F', ink: '#1B1B1B', accent: '#B08D3C', text: '#FFF8E6', carbon: '#1F3A68', metal: '#41566B'};
type Pal = typeof PAL;

export const checkFoldCrateFull = (p: FullCrateProps) => { const bad: string[] = [], P = p.pages || [], D = p.durationInFrames, s = p.shutter;
  if (P.length < 2) bad.push('at least two pages are needed');
  if (!s) bad.push('shutter is missing'); else { if (s.openAt < 20) bad.push('shutter.openAt must be 20 or more'); if (s.closeAt + CLOSE + 8 > D - AJAR) bad.push(`shutter.closeAt must be ${D - AJAR - CLOSE - 8} or less`); }
  let prev = s ? s.openAt + 24 : 0;
  P.forEach((q, i) => { const last = i === P.length - 1;
    if (last ? q.exitAt != null : q.exitAt == null) bad.push(last ? `page ${i} is the last one: remove its exitAt` : `page ${i} has no exitAt`);
    if (q.exitAt != null && q.exitAt < prev) bad.push(`page ${i} leaves at ${q.exitAt}, before the one in front of it has gone (frame ${prev})`);
    if (q.exitAt != null) prev = q.exitAt + (q.exitFrames || 26);
    (q.lines || []).forEach((l) => { const size = l.size || 62; if (l.x < 48) bad.push(`page ${i}: "${l.text}" starts left of x 48`); if (l.y - size * 0.8 < 466) bad.push(`page ${i}: "${l.text}" runs into the slip`); if (l.y > 1500) bad.push(`page ${i}: "${l.text}" is below y 1500`); });
    if (q.credit && (q.credit.size || 24) < 24) bad.push(`page ${i}: the credit is smaller than 24 px`); });
  if (s && prev > s.closeAt) bad.push('the shutter comes down before the last page is open');
  if (p.slip && p.slip.typeAt + p.slip.value.length * (p.slip.perChar || 2.2) > (s?.closeAt ?? D)) bad.push('the slip is still typing when the shutter comes down');
  if (bad.length) throw new Error('FoldCrate (full) props: ' + bad.join('; ')); };

/** How far the shutter is up, px. t = frames since frame 0 (negative at the end of the Short, so that it runs through the join). */
const shutterUp = (f: number, D: number, openAt: number, closeAt: number) => {
  if (f >= closeAt && f < D - AJAR) { const t = f - closeAt; return t < CLOSE ? interpolate(t, [0, CLOSE], [GONE, 0], {...CL, easing: Easing.bezier(0.45, 0, 0.75, 1)}) : 20 * bump(t, CLOSE, CLOSE + 7); }
  if (f > openAt + 60 && f < closeAt) return GONE;
  const t = f >= closeAt ? f - D : f, u = t + AJAR;
  return 3.4 * u + 116 * (1 - Math.exp(-u / 5)) + interpolate(t, [openAt, openAt + 24], [0, GONE], {...CL, easing: Easing.bezier(0.5, 0, 0.7, 1)});
};

const Clip: React.FC<{m: FullMedia; f: number; start: number; end: number}> = ({m, f, start, end}) => {
  const p = (Math.min(f, end + 40) - start) / Math.max(1, end - start), [z0, z1] = m.zoom || [1.04, 1.12], z = z0 + (z1 - z0) * p, [px, py] = m.pan || [0, 0];
  const pushed = (m.push || 0) * (m.hold || []).reduce((x, [a, b]) => x + interpolate(f, [a, b], [0, 1], CL), 0);
  const st: React.CSSProperties = {position: 'absolute', left: 0, top: 0, width: '100%', height: '100%', objectFit: 'cover', objectPosition: m.objectPosition || '50% 50%', transform: `translate(${px * (p - 0.5)}px, ${py * (p - 0.5)}px) scale(${z + pushed})`, filter: m.grade};
  if (m.type === 'image') return <Img src={file(m.src)} style={st} />;
  const held = (m.hold || []).reduce((x, [a, b]) => x + Math.max(0, Math.min(f, b) - a), 0);
  return <Freeze frame={Math.max(0, f - start - held)}><OffthreadVideo muted src={file(m.src)} trimBefore={m.trimBefore || 0} playbackRate={m.playbackRate || 1} style={st} /></Freeze>;
};

const Inset: React.FC<{q: FullInset; f: number; end: number; pal: Pal}> = ({q, f, end, pal}) => { if (f < q.at || (q.until != null && f > q.until + 12)) return null;
  const u = interpolate(f, [q.at, q.at + 14], [0, 1], {...CL, easing: Easing.bezier(0.15, 0.7, 0.25, 1)}), d = 1 - u + (q.until != null ? interpolate(f, [q.until, q.until + 12], [0, 1.1], {...CL, easing: Easing.in(Easing.quad)}) : 0), dir = q.from || 'right';
  return <div style={{position: 'absolute', left: q.x, top: q.y, width: q.w, height: q.h, boxSizing: 'border-box', background: pal.paper, padding: 14, transform: `translate(${dir === 'left' ? -1100 * d : dir === 'right' ? 1100 * d : 0}px, ${dir === 'bottom' ? 1500 * d : 0}px) rotate(${(q.rotate ?? 0) + 7 * d}deg)`, boxShadow: `0 ${18 + 40 * d}px ${40 + 50 * d}px rgba(0,0,0,0.6)`}}>
    <div style={{position: 'relative', width: '100%', height: '100%', overflow: 'hidden'}}><Clip m={q.media} f={f} start={q.at} end={end} /></div></div>; };

const Page: React.FC<{p: FullPage; f: number; start: number; end: number; pal: Pal; fonts: NonNullable<FoldStripProps['fonts']>}> = ({p, f, start, end, pal, fonts}) => { const s = p.scrim ?? 0.55, on = (p.lines || []).filter((l) => l.until == null || f < l.until);
  return <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#0d0b07'}}>
    <Clip m={p.media} f={f} start={start} end={end} />
    <div style={{position: 'absolute', inset: 0, background: `linear-gradient(180deg, rgba(8,6,3,${s}) 0%, rgba(8,6,3,${s * 0.55}) 34%, rgba(8,6,3,${s * 0.3}) 55%, rgba(8,6,3,${s * 0.75}) 80%, rgba(8,6,3,${s}) 100%)`}} />
    {p.band ? <div style={{position: 'absolute', left: 0, right: 0, top: p.band.y, height: p.band.h, background: `linear-gradient(180deg, rgba(8,6,3,0), rgba(8,6,3,${p.band.o ?? 0.7}) 22%, rgba(8,6,3,${p.band.o ?? 0.7}) 80%, rgba(8,6,3,0))`}} /> : null}
    {(p.insets || []).map((q, i) => <Inset key={i} q={q} f={f} end={end} pal={pal} />)}
    <svg width={W} height={H} style={{position: 'absolute', inset: 0}}>{(p.paths || []).map((q, i) => { if (f < q.from) return null; const k = interpolate(f, [q.from, q.to], [0, 1], {...CL, easing: Easing.bezier(0.45, 0, 0.3, 1)}), a = {d: q.d, pathLength: 1, strokeDasharray: '1 1', strokeDashoffset: 1 - k, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const};
      return q.fill ? <path key={i} d={q.d} fill={q.fill} stroke="rgba(8,6,3,0.7)" strokeWidth={4} opacity={k} /> : <g key={i} fill="none"><path {...a} stroke="rgba(8,6,3,0.6)" strokeWidth={(q.width || 9) + 9} /><path {...a} stroke={q.stroke || pal.accent} strokeWidth={q.width || 9} /></g>; })}</svg>
    {[true, false].map((sh) => on.map((l, i) => <PrintedLine key={i + String(sh)} l={l} f={f} pal={pal} fonts={fonts} shadeOnly={sh} />))}
    {p.credit ? <div style={{position: 'absolute', left: 48, top: p.credit.y ?? 1424, padding: '7px 14px 3px', background: 'rgba(12,9,5,0.72)', color: '#F6EFDC', fontSize: p.credit.size || 24, lineHeight: 1.3, whiteSpace: 'pre', ...fontOf('type')}}>{p.credit.text}</div> : null}
  </div>; };

/** The bare edge of a board, seen while it turns. */
const Edge: React.FC<{side: 'left' | 'right' | 'bottom'; o: number; pal: Pal}> = ({side, o, pal}) => <div style={{position: 'absolute', [side]: 0, ...(side === 'bottom' ? {left: 0, right: 0, height: 13} : {top: 0, bottom: 0, width: 13}), opacity: o, background: `linear-gradient(${side === 'bottom' ? 180 : 90}deg, ${mixHex(pal.paperEdge, '#3a2a10', 0.35)}, ${pal.paper} 45%, ${mixHex(pal.paperEdge, '#3a2a10', 0.5)})`} as React.CSSProperties} />;

const swing = (f: number, at: number, n: number) => { const t = (f - at) / n; return t <= 0 ? 0 : t < 0.14 ? interpolate(t, [0, 0.14], [0, 5], {...CL, easing: Easing.out(Easing.quad)}) : interpolate(t, [0.14, 1], [5, 93], {...CL, easing: Easing.bezier(0.5, 0.04, 0.6, 1)}); };

const Leaving: React.FC<{how: FullPage['exit']; f: number; at: number; n: number; pal: Pal; face: React.ReactNode}> = ({how = 'doors', f, at, n, pal, face}) => {
  const seam = interpolate(f, [at - 9, at], [0, 1], CL); if (f < at - 9) return <>{face}</>;
  if (how === 'shutter') { const u = interpolate(f, [at, at + n], [0, 1], {...CL, easing: Easing.bezier(0.55, 0, 0.7, 1)});
    return <div style={{position: 'absolute', inset: 0, transform: `translateY(${-u * (H + 60)}px)`, boxShadow: '0 30px 60px rgba(0,0,0,0.7)'}}>{face}<div style={{position: 'absolute', inset: 0, opacity: 0.55 * seam, background: 'repeating-linear-gradient(180deg, rgba(255,255,255,0.28) 0 5px, rgba(0,0,0,0) 5px 88px, rgba(0,0,0,0.55) 88px 96px)'}} /><Edge side="bottom" o={seam} pal={pal} /></div>; }
  const a = swing(f, at, n), e = Math.min(1, a / 4), z = {backfaceVisibility: 'hidden' as const, overflow: 'hidden' as const, position: 'absolute' as const};
  if (how === 'hatch') return <div style={{...z, inset: 0, transformOrigin: '50% 0%', transform: `rotateX(${-a}deg)`}}>{face}<div style={{position: 'absolute', inset: 0, background: `rgba(10,8,4,${0.75 * sinD(Math.min(90, a))})`}} /><Edge side="bottom" o={e} pal={pal} /></div>;
  if (how === 'side') return <div style={{...z, inset: 0, transformOrigin: '0% 50%', transform: `rotateY(${-a}deg)`}}>{face}<DoorShade a={a} side={-1} /><Edge side="right" o={e} pal={pal} /></div>;
  return <>{[0, 1].map((s) => { const b = swing(f, at + s * 2, n - 2); return <div key={s} style={{...z, left: s * HALF, top: 0, width: HALF, height: H, transformOrigin: s ? '100% 50%' : '0% 50%', transform: `rotateY(${(s ? 1 : -1) * b}deg)`}}>
    <div style={{position: 'absolute', left: -s * HALF, top: 0, width: W, height: H}}>{face}</div><DoorShade a={b} side={s ? 1 : -1} /><div style={{position: 'absolute', [s ? 'left' : 'right']: 0, top: 0, bottom: 0, width: 3, opacity: seam, background: 'rgba(8,5,1,0.85)'} as React.CSSProperties} /><Edge side={s ? 'left' : 'right'} o={Math.min(1, b / 4)} pal={pal} /></div>; })}</>;
};

/** The small header: the blank line again, and under it whose account this is. */
const Slip: React.FC<{q: FullCrateProps['slip']; f: number; blink: boolean; pal: Pal}> = ({q, f, blink, pal}) => { const n = Math.max(0, Math.floor((f - q.typeAt) / (q.perChar || 2.2))), typing = n > 0 && n < q.value.length + 3;
  return <div style={{position: 'absolute', left: 36, top: 288, width: 828, height: 172, boxShadow: '0 12px 30px rgba(0,0,0,0.55)'}}>
    <div style={{position: 'absolute', inset: 0, background: pal.paper, overflow: 'hidden'}}><Fibre />
      <div style={{position: 'absolute', left: 16, top: 54, fontSize: 32, color: pal.carbon, whiteSpace: 'pre', ...fontOf('anton'), letterSpacing: 1.5}}>{q.label}</div>
      <div style={{position: 'absolute', left: 178, right: 18, top: 108, height: 4, background: `repeating-linear-gradient(90deg, ${mixHex(pal.accent, '#5a3c06', 0.3)} 0 14px, transparent 14px 23px)`}} />
      <div style={{position: 'absolute', right: 18, top: 9, fontSize: 25, color: pal.carbon, whiteSpace: 'pre', ...fontOf('type')}}>{q.note || 'Our illustration'}</div>
      {n === 0 && blink ? <div style={{position: 'absolute', left: 182, top: 52, width: 22, height: 48, background: pal.carbon}} /> : null}
      <div style={{position: 'absolute', left: 182, top: 51}}><Typed text={q.value} n={n} size={50} pal={pal} seed="slip" caret={typing} /></div>
    </div>
    <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 44, background: pal.carbon, color: '#FFFFFF', fontSize: 27, lineHeight: '49px', paddingLeft: 16, whiteSpace: 'pre', ...fontOf('type')}}>{q.account}</div>
  </div>; };

/** The shutter with the huge blank form. t = frames since frame 0, negative before the join. */
const Shutter: React.FC<{q: FullCrateProps['shutter']; up: number; t: number; blink: boolean; pal: Pal; seed: string; zoom: number}> = ({q, up, t, blink, pal, seed, zoom}) => { const m = pal.metal, line = mixHex(pal.carbon, pal.paper, 0.1), slat = 96;
  const dent = (k: number) => rnd(seed + 'd' + k, 0, 0.16);
  return <div style={{position: 'absolute', left: 0, right: 0, top: -140 - up, height: H + 140, boxShadow: '0 26px 60px 8px rgba(0,0,0,0.75)'}}>
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: m}}>
      {Array.from({length: 22}, (_, k) => <div key={k} style={{position: 'absolute', left: 0, right: 0, bottom: k * slat, height: slat, background: `linear-gradient(180deg, ${mixHex(m, '#05080c', 0.62)} 0%, ${mixHex(m, '#ffffff', 0.34 - dent(k))} 9%, ${mixHex(m, '#ffffff', 0.1)} 30%, ${mixHex(m, '#0a0f16', 0.12 + dent(k))} 70%, ${mixHex(m, '#05080c', 0.5)} 100%)`}} />)}
      <svg width={W} height={H + 140} style={{position: 'absolute', inset: 0}}>{Array.from({length: 70}, (_, k) => { const x = random(seed + 'sx' + k) * W, y = random(seed + 'sy' + k) * (H + 140); return <path key={k} d={`M ${x} ${y} l ${rnd(seed + 'sl' + k, -30, 60)} ${rnd(seed + 'sm' + k, -8, 26)}`} stroke={k % 3 ? 'rgba(230,238,245,0.2)' : 'rgba(110,62,26,0.5)'} strokeWidth={rnd(seed + 'sw' + k, 0.8, 4)} strokeLinecap="round" />; })}</svg>
      <Fibre o={0.35} />
      <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(90% 60% at 45% 46%, rgba(255,240,205,0.16), rgba(0,0,0,0.42))'}} />
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 46, background: `linear-gradient(180deg, ${mixHex(pal.accent, '#fff3c9', 0.4)}, ${pal.accent} 40%, ${mixHex(pal.accent, '#1a1002', 0.65)})`}} />
    </div>
    {/* the form, taped to the shutter */}
    <div style={{position: 'absolute', left: 22, top: 140 + 410, width: 1036, height: 1120, transformOrigin: '44% 46%', transform: `rotate(-0.6deg) scale(${zoom})`, boxShadow: '0 16px 34px rgba(0,0,0,0.55)'}}>
      <div style={{position: 'absolute', inset: 0, background: mixHex(pal.paper, '#ffffff', 0.25), overflow: 'hidden'}}><Fibre />
        <div style={{position: 'absolute', left: 48, top: 28, fontSize: 48, letterSpacing: 2, color: pal.carbon, whiteSpace: 'pre', ...fontOf('anton')}}>{q.title || 'AIR CARGO NOTE'}</div>
        <div style={{position: 'absolute', left: 48, right: 34, top: 112, height: 5, background: line}} />
        {(q.fields || []).slice(0, 2).map((b, i) => <div key={i} style={{position: 'absolute', left: 48 + i * 416, top: 138, width: 400, height: 142, boxSizing: 'border-box', border: `3px solid ${line}`}}><div style={{padding: '6px 14px', fontSize: 27, color: pal.carbon, background: `${pal.carbon}1c`, ...fontOf('type')}}>{b.label}</div><div style={{padding: '10px 14px'}}><Typed text={b.value} n={99} size={54} pal={pal} seed={b.label} /></div></div>)}
        <div style={{position: 'absolute', left: 46, top: 292, fontSize: 222, lineHeight: 1.18, color: pal.carbon, whiteSpace: 'pre', ...fontOf('anton')}}>{q.label}</div>
        <div style={{position: 'absolute', left: 48, top: 800, width: 816, height: 11, background: pal.ink}} />
        {blink ? <div style={{position: 'absolute', left: 58, top: 590, width: 92, height: 190, background: pal.ink}} /> : null}
        <div style={{position: 'absolute', left: 48, top: 850, fontSize: 78, lineHeight: 1.2, fontWeight: 600, color: pal.ink, whiteSpace: 'pre', opacity: interpolate(t, [-AJAR - 4, -AJAR + 4], [0, 1], CL), ...fontOf('serifItalic')}}>{q.line}</div>
        <div style={{position: 'absolute', left: 48, top: 1048, fontSize: 28, color: pal.carbon, whiteSpace: 'pre', ...fontOf('type')}}>{q.note || 'Our illustration'}</div>
        {q.account ? <div style={{position: 'absolute', left: 48, top: 1004, fontSize: 28, color: pal.carbon, whiteSpace: 'pre', ...fontOf('type')}}>{q.account}</div> : null}
      </div>
      {[[-64, -40, -38], [900, -30, 34], [-36, 1082, 36], [910, 1080, -34]].map(([x, y, r], i) => <div key={i} style={{position: 'absolute', left: x, top: y, width: 170, height: 58, transform: `rotate(${r}deg)`, background: 'linear-gradient(180deg, rgba(214,190,128,0.9), rgba(190,162,98,0.86))', boxShadow: '0 3px 7px rgba(0,0,0,0.35)'}} />)}
    </div>
  </div>; };

export const FoldCrateFull: React.FC<FullCrateProps> = (props) => {
  const f = useCurrentFrame(), {pages: P, durationInFrames: D, seed = 'crate', shutter: q, slip} = props;
  const pal: Pal = {...PAL, ...(props.palette || {})}, fonts = {line: 'serifItalic', big: 'anton', source: 'type', ...(props.fonts || {})}, N = P.length;
  const up = shutterUp(f, D, q.openAt, q.closeAt), tail = f >= q.closeAt, shut = f >= q.closeAt + CLOSE, t = tail ? f - D : f;
  const beats = Math.max(1, Math.round(D / 28)), blink = ((f * beats) / D + 0.25) % 1 < 0.62; // whole blinks, lit across the join
  const w = (2 * Math.PI * t) / D, zoom = 1.012 + 0.012 * Math.sin(w * 6), sway = Math.sin(w * 5) * 3; // whole turns, so both run through the join
  const g = shut ? t : f; // behind the shut shutter the first page is waiting again
  const from = (k: number) => (k === 0 ? -60 : P[k - 1].exitAt!), to = (k: number) => P[k].exitAt ?? q.closeAt + CLOSE, len = (k: number) => P[k].exitFrames || 26;
  return <AbsoluteFill style={{background: '#0c0a06', overflow: 'hidden'}}>
    {up > 0 ? <><AbsoluteFill style={{perspective: 2400, perspectiveOrigin: '50% 45%'}}>
      {P.map((_, k) => k).reverse().map((k) => { if (g < from(k) || (k < N - 1 && g >= to(k) + len(k))) return null;
        const o = k === 0 ? 1 : interpolate(g, [from(k), from(k) + len(k - 1)], [0, 1], {...CL, easing: Easing.out(Easing.quad)});
        const face = <><Page p={P[k]} f={g} start={from(k)} end={to(k)} pal={pal} fonts={fonts} />{o < 1 ? <div style={{position: 'absolute', inset: 0, background: `rgba(6,4,1,${0.62 * (1 - o)})`}} /> : null}</>;
        return <AbsoluteFill key={k} style={{transform: `scale(${1 + 0.05 * (1 - o)})`, transformStyle: 'preserve-3d'}}>{k < N - 1 ? <Leaving how={P[k].exit} f={g} at={to(k)} n={len(k)} pal={pal} face={face} /> : face}</AbsoluteFill>; })}
    </AbsoluteFill>
    <div style={{position: 'absolute', inset: 0, transform: `translateX(${sway}px)`}}><Slip q={slip} f={g} blink={blink} pal={pal} /></div></> : null}
    {up < GONE ? <Shutter q={q} up={up} t={t} blink={blink} pal={pal} seed={seed} zoom={zoom} /> : null}
    {props.debug ? <SafeGuide /> : null}
    <FoldAudio audio={props.audio} />
  </AbsoluteFill>;
};
