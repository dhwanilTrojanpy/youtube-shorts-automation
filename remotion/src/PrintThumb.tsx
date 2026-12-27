// Your Channel "print" thumbnail (docs/rules/04_STYLE.md part D): a real black-and-white photo cut out by hand on paper,
// ONE accent colour, 2 to 4 words in the heavy condensed face, one small real item as proof.
// No glow, no gradient background, no arrows or circles, nothing important bottom-right (YouTube's time stamp).
// Drawn at 1280x720; the title card art is the same composition rendered with --scale=1.5 (1920x1080, not an upscale).
// The pictures are prepared by tools/thumb_studio.py (print method). Second Channel does not use this file.
import React, {useEffect, useState} from 'react';
import {CHANNEL_MARK} from './channelBrand';
import {AbsoluteFill, Img, continueRender, delayRender, random, staticFile} from 'remotion';
import {measureText} from '@remotion/layout-utils';
import {loadFont as loadAnton} from '@remotion/google-fonts/Anton';
import {loadFont as loadType} from '@remotion/google-fonts/SpecialElite';
import {loadFont as loadDisplay} from '@remotion/google-fonts/DMSerifDisplay';
import {loadFont as loadSerif} from '@remotion/google-fonts/SourceSerif4';
import {uCond, uType} from './longformFonts';

const FONTS = [
  loadAnton('normal', {weights: ['400'], subsets: ['latin']}),
  loadType('normal', {weights: ['400'], subsets: ['latin']}),
  loadDisplay('normal', {weights: ['400'], subsets: ['latin']}),
  loadSerif('normal', {weights: ['400', '600', '700', '900'], subsets: ['latin']}),
  loadSerif('italic', {weights: ['400', '600'], subsets: ['latin']}),
];

/** Holds the render until the shared fonts are in, so text can be measured and fitted exactly. */
export const useLongformFonts = (): boolean => {
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender('longform fonts'));
  useEffect(() => {
    Promise.all(FONTS.map((f) => f.waitUntilDone())).then(() => { setReady(true); continueRender(handle); })
      .catch(() => { setReady(true); continueRender(handle); });
  }, [handle]);
  return ready;
};

export type Direction = 'folded' | 'casefile' | 'marker';
export type PrintLayout = 'left' | 'right' | 'panels';
export type PrintThumbProps = {
  words: string;             // 2 to 4 words; *stars* around the key word; "/" forces a line break
  layout: PrintLayout;       // left: portrait left, words right. right: mirrored. panels: portrait sliced into paper panels
  accent: string;            // the ONE accent colour
  paper: 'cream' | 'grey';
  subject?: string;          // cut-out with the hand-cut white border (staticFile path, transparent PNG)
  subjectPlain?: string;     // the same cut-out without the border
  photo?: string;            // the whole photo in black and white: "panels" slices this (falls back to the cut-out)
  focus?: [number, number];  // where the head is in the photo (0..1), so the panels centre on it
  proof?: string;            // one small real item: headline scrap, document corner, map tile
  tag?: string;              // optional short typed label, e.g. "THE FULL STORY"
  direction?: Direction;     // brand look: how the key word is set and the small brand detail
  seed?: string;
  anim?: number;             // frames (30 a second) since the card began: the layers assemble live for the video's title card. Omit for a still.
};

export const PAPERS = {
  cream: {bg: '#ece2cc', ink: '#161412', sheet: '#f8f4ea', panel: '#d2c6ac'},
  grey: {bg: '#cbc8c1', ink: '#141414', sheet: '#f6f4ef', panel: '#b3b0a8'},
};

// the marker brand's own paper (owner's pick, 2026-12-23): the banner's light warm grey, a shade deeper so a thumbnail holds on a white page
export const MARKER_PAPER = {bg: '#dedbd3', ink: '#111111', sheet: '#f8f7f3', panel: '#c2bfb7'};
export const MARKER_YELLOW = '#ffd400';
const ramp = (anim: number | undefined, start: number, dur = 8) => { if (anim == null) return 1; const t = Math.min(1, Math.max(0, (anim - start) / dur)); return 1 - Math.pow(1 - t, 3); };

const lum = (hex: string) => {
  const h = hex.replace('#', ''); const n = parseInt(h.length === 3 ? h.split('').map((c) => c + c).join('') : h, 16);
  const [r, g, b] = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((v) => v / 255);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};

/** Procedural paper: flat colour, soft mottling, fine grain, a few fibres. No picture files. */
export const PaperBg: React.FC<{color: string; w: number; h: number; seed?: string; fibres?: number; strength?: number}> = ({color, w, h, seed = 'p', fibres = 60, strength = 1}) => {
  const id = 'pb' + seed.replace(/[^a-z0-9]/gi, '');
  const u = w / 1280;
  const fib = new Array(fibres).fill(0).map((_, i) => {
    const x = random(seed + 'x' + i) * w, y = random(seed + 'y' + i) * h, a = random(seed + 'a' + i) * Math.PI, l = (7 + random(seed + 'l' + i) * 18) * u;
    const bend = (random(seed + 'b' + i) - 0.5) * l * 0.7;
    const dx = Math.cos(a) * l, dy = Math.sin(a) * l;
    return {d: `M ${x.toFixed(1)} ${y.toFixed(1)} q ${(dx / 2 - Math.sin(a) * bend).toFixed(1)} ${(dy / 2 + Math.cos(a) * bend).toFixed(1)} ${dx.toFixed(1)} ${dy.toFixed(1)}`,
      light: random(seed + 'c' + i) > 0.55, o: 0.03 + random(seed + 'o' + i) * 0.05};
  });
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} style={{position: 'absolute', left: 0, top: 0}}>
      <defs>
        <filter id={id + 'g'} x="0" y="0" width="100%" height="100%">
          <feTurbulence type="fractalNoise" baseFrequency={0.85 / u} numOctaves={2} seed={Math.floor(random(seed + 'g') * 90) + 1} />
          <feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.7 0 0 0 -0.62" />
        </filter>
        <filter id={id + 'w'} x="0" y="0" width="100%" height="100%">
          <feTurbulence type="fractalNoise" baseFrequency={0.9 / u} numOctaves={2} seed={Math.floor(random(seed + 'w') * 90) + 3} />
          <feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 1.7 0 0 -0.66" />
        </filter>
        <filter id={id + 'm'} x="0" y="0" width="100%" height="100%">
          <feTurbulence type="fractalNoise" baseFrequency={0.0045 / u} numOctaves={3} seed={Math.floor(random(seed + 'm') * 90) + 5} />
          <feColorMatrix type="matrix" values="0 0 0 0 0.2  0 0 0 0 0.15  0 0 0 0 0.08  2.2 0 0 0 -0.85" />
        </filter>
      </defs>
      <rect width={w} height={h} fill={color} />
      <rect width={w} height={h} filter={`url(#${id}m)`} opacity={0.07 * strength} />
      <rect width={w} height={h} filter={`url(#${id}g)`} opacity={0.16 * strength} />
      <rect width={w} height={h} filter={`url(#${id}w)`} opacity={0.22 * strength} />
      {fib.map((f, i) => <path key={i} d={f.d} fill="none" stroke={f.light ? '#ffffff' : '#3a2f22'} strokeWidth={0.8 * u} strokeLinecap="round" opacity={(f.light ? f.o * 3 : f.o) * strength} />)}
    </svg>
  );
};

/** One highlighter pass: a slightly slanted band with uneven edges and blunt chisel ends. Flat colour, multiply. */
export const MarkerStroke: React.FC<{w: number; h: number; color: string; seed?: string; reveal?: number; style?: React.CSSProperties}> = ({w, h, color, seed = 'm', reveal = 1, style}) => {
  // two overlapping passes of a chisel tip: straight, parallel edges with a slight wobble, slanted ends
  const j = (k: string, amt: number) => (random(seed + k) - 0.5) * h * amt;
  const slant = 0.16; // the chisel tip: both passes share one slanted end
  const pass = (y0: number, y1: number, k: string, dx: number) => {
    const n = 4; const top: string[] = []; const bot: string[] = [];
    for (let i = 0; i <= n; i++) {
      const x = dx + (i / n) * w, lift = (i / n) * h * 0.04;
      top.push(`${(x - slant * y0 * h).toFixed(1)} ${(y0 * h - lift + j(k + 't' + i, 0.02)).toFixed(1)}`);
      bot.push(`${(x - slant * y1 * h).toFixed(1)} ${(y1 * h - lift + j(k + 'b' + i, 0.02)).toFixed(1)}`);
    }
    return `M ${top.join(' L ')} L ${bot.reverse().join(' L ')} Z`;
  };
  const d = pass(0.05, 0.60, 'a', h * 0.08);
  const d2 = pass(0.44, 0.97, 'c', h * 0.08 + w * 0.008);
  const id = 'ms' + seed.replace(/[^a-z0-9]/gi, '');
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} style={{position: 'absolute', overflow: 'visible', mixBlendMode: 'multiply', ...style}}>
      <defs><clipPath id={id}><rect x={-h * 0.2} y={-h * 0.3} width={(w + h * 0.4) * reveal} height={h * 1.6} /></clipPath></defs>
      <g clipPath={`url(#${id})`}>
        <path d={d} fill={color} stroke={color} strokeWidth={h * 0.045} strokeLinejoin="round" />
        <path d={d2} fill={color} stroke={color} strokeWidth={h * 0.045} strokeLinejoin="round" />
        <path d={pass(0.455, 0.585, 'o', h * 0.08 + w * 0.008)} fill="#000" opacity={0.055} />
      </g>
    </svg>
  );
};

type Tok = {t: string; key: boolean};
type Line = {toks: Tok[]; text: string; size: number; width: number};

const parseWords = (words: string): Tok[][] => {
  const forced = words.includes('/');
  const toks: (Tok | 'br')[] = [];
  words.split(/(\*[^*]+\*|\/)/).filter((s) => s.trim()).forEach((part) => {
    if (part === '/') { toks.push('br'); return; }
    const key = part.startsWith('*');
    (key ? [part.slice(1, -1).trim()] : part.trim().split(/\s+/)).forEach((t) => toks.push({t: t.toUpperCase(), key}));
  });
  const lines: Tok[][] = [];
  if (forced) {
    let cur: Tok[] = [];
    toks.forEach((t) => { if (t === 'br') { if (cur.length) lines.push(cur); cur = []; } else cur.push(t); });
    if (cur.length) lines.push(cur);
    return lines;
  }
  // one word a line; a short joining word (THE, OF, TO, VS) rides with the word after it
  const all = toks.filter((t) => t !== 'br') as Tok[];
  for (let i = 0; i < all.length; i++) {
    const t = all[i];
    if (!t.key && t.t.length <= 3 && i + 1 < all.length && !all[i + 1].key && (t.t.length + all[i + 1].t.length) <= 10) { lines.push([t, all[i + 1]]); i++; }
    else lines.push([t]);
  }
  return lines;
};

const fitLines = (words: string, W: number, H: number, maxSize: number): Line[] => {
  const raw = parseWords(words);
  const lines: Line[] = raw.map((toks) => {
    const text = toks.map((t) => t.t).join(' ');
    const w100 = measureText({text, fontFamily: uCond, fontSize: 100, fontWeight: '400', validateFontIsLoaded: false}).width;
    const size = Math.min(maxSize, (W / Math.max(1, w100)) * 100);
    return {toks, text, size, width: (w100 * size) / 100};
  });
  const keySize = Math.max(0, ...lines.filter((l) => l.toks.some((t) => t.key)).map((l) => l.size));
  if (keySize) lines.forEach((l) => { if (l.size > keySize) { l.width *= keySize / l.size; l.size = keySize; } });
  const total = lines.reduce((a, l) => a + l.size * LH, 0);
  if (total > H) { const k = H / total; lines.forEach((l) => { l.size *= k; l.width *= k; }); }
  return lines;
};
const LH = 1.04; // Anton line box per font size: caps fill about 0.73 of it, so lines sit close but never touch

const WordStack: React.FC<{words: string; x: number; y: number; W: number; H: number; align: 'left' | 'right'; accent: string; ink: string; sheet: string; direction?: Direction; seed: string; anim?: number}> = ({words, x, y, W, H, align, accent, ink, sheet, direction, seed, anim}) => {
  const lines = fitLines(words, W, H, 232);
  const bright = lum(accent) > 0.55;
  // how the key word is set: marker -> black on a highlighter stroke; casefile or a pale accent -> on an accent block; else in the accent colour
  const mode: 'stroke' | 'block' | 'colour' = direction === 'marker' ? 'stroke' : (direction === 'casefile' || bright) ? 'block' : 'colour';
  let top = y;
  return (
    <>
      {lines.map((l, i) => {
        const hasKey = l.toks.some((t) => t.key);
        const lineTop = top; top += l.size * LH;
        const left = align === 'left' ? x : x + W - l.width;
        const capTop = lineTop + l.size * 0.19, capH = l.size * 0.76;
        const inT = ramp(anim, 16 + i * 6, 6), mk = ramp(anim, 22 + i * 6, 12); // the line slams on, then its marker stroke is drawn
        return (
          <React.Fragment key={i}>
            {hasKey && mode === 'stroke' ? <MarkerStroke w={l.width + l.size * 0.16} h={capH * 1.08} color={accent} seed={seed + i} reveal={mk} style={{left: left - l.size * 0.08, top: capTop - capH * 0.04, transform: 'rotate(-1.2deg)'}} /> : null}
            {hasKey && mode === 'block' ? <div style={{position: 'absolute', left: left - l.size * 0.09, top: capTop - capH * 0.09, width: l.width + l.size * 0.18, height: capH * 1.18, background: accent, transform: `rotate(-1.4deg) scaleX(${mk})`, transformOrigin: '0 50%',
              boxShadow: `${l.size * 0.02}px ${l.size * 0.03}px 0 rgba(0,0,0,0.22)`}} /> : null}
            <div style={{position: 'absolute', left, top: lineTop, fontFamily: uCond, fontSize: l.size, lineHeight: LH, whiteSpace: 'nowrap', color: ink, letterSpacing: 0, opacity: Math.min(1, inT * 2), transformOrigin: '0 60%',
              transform: `${hasKey && mode !== 'colour' ? `rotate(${mode === 'stroke' ? -1.2 : -1.4}deg) ` : ''}scale(${1.3 - 0.3 * inT})`}}>
              {l.toks.map((t, k) => <span key={k} style={{color: t.key ? (mode === 'colour' ? accent : mode === 'block' ? (bright ? ink : sheet) : ink) : ink}}>{k ? ' ' : ''}{t.t}</span>)}
            </div>
          </React.Fragment>
        );
      })}
    </>
  );
};

const paperShadow = 'drop-shadow(3px 4px 0px rgba(20,16,10,0.20)) drop-shadow(8px 14px 14px rgba(20,16,10,0.22))';

const Proof: React.FC<{src: string; x: number; y: number; w: number; h: number; rot: number; sheet: string; t?: number}> = ({src, x, y, w, h, rot, sheet, t = 1}) => (
  <div style={{position: 'absolute', left: x, top: y, width: w, height: h, transform: `translateY(${(1 - t) * -50}px) rotate(${rot + (1 - t) * 9}deg) scale(${1 + (1 - t) * 0.1})`, opacity: Math.min(1, t * 3), background: sheet, padding: 7, boxSizing: 'border-box', filter: paperShadow}}>
    <Img src={staticFile(src)} style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: 'center top', display: 'block'}} />
  </div>
);

const Tag: React.FC<{text: string; x: number; y: number; ink: string; sheet: string; direction?: Direction; accent: string}> = ({text, x, y, ink, sheet, direction, accent}) => (
  direction === 'casefile' ?
    <div style={{position: 'absolute', left: x, top: y, background: sheet, borderTop: `7px solid ${accent}`, padding: '8px 16px 5px', fontFamily: uType, fontSize: 25, letterSpacing: 2.5, color: ink, transform: 'rotate(-1deg)', filter: paperShadow, whiteSpace: 'nowrap'}}>{text.toUpperCase()}</div> :
    <div style={{position: 'absolute', left: x, top: y, background: ink, padding: '7px 15px 5px', fontFamily: uType, fontSize: 24, letterSpacing: 2.5, color: sheet, whiteSpace: 'nowrap'}}>{text.toUpperCase()}</div>
);

const PANELS = [
  {x: 0.0, w: 0.235, top: 0.10, h: 0.80, rot: -0.9},
  {x: 0.255, w: 0.235, top: 0.0, h: 0.93, rot: 0.5},
  {x: 0.51, w: 0.235, top: 0.07, h: 0.93, rot: -0.4},
  {x: 0.765, w: 0.235, top: 0.17, h: 0.70, rot: 1.0},
];

export const PrintThumb: React.FC<PrintThumbProps> = (p) => {
  const ready = useLongformFonts();
  const P = p.direction === 'marker' && p.paper !== 'cream' ? MARKER_PAPER : PAPERS[p.paper] || PAPERS.cream;
  const an = p.anim;
  const tSheet = ramp(an, 0, 9), tSubj = ramp(an, 4, 11), tTag = ramp(an, 13, 5), tProof = ramp(an, 32, 8), tMark = ramp(an, 40, 9);
  const seed = p.seed || p.words;
  if (!ready) return null;
  const W = 1280, H = 720;
  const mirror = p.layout === 'left';   // "left" = portrait on the left, words on the right
  const subj = p.subject;
  const plain = p.subjectPlain || p.subject;
  const hasTag = !!p.tag;
  const wordsTop = hasTag ? 108 : 50;
  // the text column; the photo side takes the rest. The proof scrap sits at the inner bottom edge of the photo, over it.
  const col = p.layout === 'panels' ? {x: 52, w: 486} : mirror ? {x: 752, w: 476} : {x: 52, w: 488};
  const proofH = 190, proofW = 292;
  const wordsH = (mirror ? 612 : 690) - wordsTop;   // "left" keeps the words clear of YouTube's time stamp, bottom right
  const proofPos = p.layout === 'panels' ? {x: 562, y: 526, rot: -3.2} : mirror ? {x: 448, y: 506, rot: 3.2} : {x: 584, y: 504, rot: -3.2};
  const photo = mirror ? {left: -14, width: 650} : {left: W - 646, width: 650};
  const blockX = mirror ? 96 : W - 520;

  return (
    <AbsoluteFill style={{background: P.bg, overflow: 'hidden'}}>
      <PaperBg color={P.bg} w={W} h={H} seed={seed} />

      {p.layout !== 'panels' ? <>
        {/* the one accent: a flat sheet of coloured paper behind the head */}
        <div style={{position: 'absolute', left: blockX, top: 58, width: 410, height: 520, background: p.accent, transform: `translateY(${(1 - tSheet) * -70}px) rotate(${(mirror ? -3 : 3) + (1 - tSheet) * 7}deg)`, opacity: Math.min(1, tSheet * 3), filter: paperShadow}}>
          <PaperBg color={p.accent} w={410} h={520} seed={seed + 'acc'} fibres={40} strength={0.7} />
        </div>
        {subj ? <Img src={staticFile(subj)} style={{position: 'absolute', left: photo.left, width: photo.width, top: 26, height: H + 4, objectFit: 'contain', objectPosition: 'center bottom',
          transform: `translateY(${(1 - tSubj) * 46}%) rotate(${(mirror ? -1.2 : 1.2) + (1 - tSubj) * (mirror ? -4 : 4)}deg)`, opacity: Math.min(1, tSubj * 4), transformOrigin: '50% 100%', filter: paperShadow}} /> : null}
      </> : null}

      {p.layout === 'panels' ? (() => {
        const area = {x: 632, y: 24, w: 622, h: 716};
        return <>
          {PANELS.map((q, i) => {
            const px = area.x + q.x * area.w, pw = q.w * area.w, py = area.y + q.top * area.h, ph = q.h * area.h;
            const tint = i === 1; const tp = ramp(an, 2 + i * 4, 9);
            return (
              <div key={i} style={{position: 'absolute', left: px, top: py, width: pw, height: ph, transform: `translateY(${(1 - tp) * (i % 2 ? 90 : -90)}px) rotate(${q.rot + (1 - tp) * (i % 2 ? 5 : -5)}deg)`, opacity: Math.min(1, tp * 3), background: P.sheet, padding: 6, boxSizing: 'border-box', filter: paperShadow}}>
                <div style={{position: 'relative', width: '100%', height: '100%', overflow: 'hidden', background: tint ? p.accent : P.panel}}>
                  {p.photo || plain ? <Img src={staticFile(p.photo || plain!)} style={{position: 'absolute', left: area.x - px - 6 - 30, top: area.y - py - 6 + 14, width: area.w + 60, height: area.h, objectFit: 'cover',
                    objectPosition: p.photo && p.focus ? `${p.focus[0] * 100}% ${Math.max(0, p.focus[1] * 100 - 14)}%` : 'center top',
                    transform: p.photo ? 'scale(1.3)' : undefined, transformOrigin: p.photo && p.focus ? `${p.focus[0] * 100}% ${p.focus[1] * 100 + 8}%` : '50% 30%',
                    mixBlendMode: tint || !p.photo ? 'multiply' : undefined, filter: tint ? 'contrast(1.2) brightness(1.12)' : undefined}} /> : null}
                </div>
              </div>
            );
          })}
        </>;
      })() : null}

      {hasTag ? <div style={{opacity: tTag}}><Tag text={p.tag!} x={col.x} y={48} ink={P.ink} sheet={P.sheet} direction={p.direction} accent={p.accent} /></div> : null}
      <WordStack words={p.words} x={col.x} y={wordsTop} W={col.w} H={wordsH} align="left" accent={p.accent} ink={P.ink} sheet={P.sheet} direction={p.direction} seed={seed} anim={an} />
      {p.proof && tProof > 0 ? <Proof src={p.proof} x={proofPos.x} y={proofPos.y} w={proofW} h={proofH} rot={proofPos.rot} sheet={P.sheet} t={tProof} /> : null}

      {/* the marker brand's mark: the highlighter block with the channel's letters, small, at the top of the words column (never bottom right) */}
      {p.direction === 'marker' ? (
        <div style={{position: 'absolute', left: col.x + col.w - 78, top: 38, width: 78, height: 56}}>
          <div style={{position: 'absolute', left: 0, top: 2, width: 78 * tMark, height: 50, background: MARKER_YELLOW, transform: 'rotate(-4deg)', transformOrigin: '0 50%'}} />
          <div style={{position: 'absolute', left: 0, top: 24, width: 78 * tMark, height: 7, background: '#e0b800', opacity: 0.55, transform: 'rotate(-4deg)', transformOrigin: '0 50%'}} />
          <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: uCond, fontSize: 43, lineHeight: 1, color: '#111', letterSpacing: 0.5, opacity: tMark}}>{CHANNEL_MARK}</div>
        </div>) : null}

      {/* small brand detail */}
      {p.direction === 'folded' ? (() => { const f = 78; const onLeft = mirror; return (
        <svg width={W} height={H} style={{position: 'absolute'}}>
          {onLeft ? <>
            <polygon points={`0,0 ${f},0 0,${f}`} fill="#171512" />
            <polygon points={`${f + 3},5 ${f + 3},${f + 5} 3,${f + 5}`} fill="rgba(0,0,0,0.18)" />
            <polygon points={`${f},0 ${f},${f} 0,${f}`} fill={p.accent} />
          </> : <>
            <polygon points={`${W - f},0 ${W},0 ${W},${f}`} fill="#171512" />
            <polygon points={`${W - f - 3},5 ${W - 3},${f + 5} ${W - f - 3},${f + 5}`} fill="rgba(0,0,0,0.18)" />
            <polygon points={`${W - f},0 ${W},${f} ${W - f},${f}`} fill={p.accent} />
          </>}
        </svg>); })() : null}
    </AbsoluteFill>
  );
};
