// Your Channel: three paper-and-print brand directions for the owner to pick from (docs/rules/04_STYLE.md part D).
//   folded   : serif wordmark on cream paper, one red folded corner
//   casefile : a dossier tab and a rubber-stamp mark on manila
//   marker   : black condensed wordmark with one yellow highlighter stroke
// Each direction has an avatar, a banner, a watermark, a 3 s end logo and a thumbnail look (PrintThumb.tsx).
// Nothing here changes the live brand (Brand.tsx / brandPick.ts). Rendered by tools/longform_brand.py.
import React from 'react';
import {CHANNEL_MARK, CHANNEL_NAME, CHANNEL_TAGLINE, WORD_1, WORD_2} from './channelBrand';
import {AbsoluteFill, Composition, Easing, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {measureText} from '@remotion/layout-utils';
import {uCond, uDisplay, uSerif, uType} from './longformFonts';
import {Direction, MarkerStroke, PaperBg, PrintThumb, PrintThumbProps, useLongformFonts} from './PrintThumb';

export const TAGLINE = CHANNEL_TAGLINE;
export const NAME = CHANNEL_NAME;

export const UB = {
  folded: {paper: '#efe5cd', sheet: '#f6efdc', desk: '#e3d6b8', ink: '#1b1916', accent: '#c4281c', accentDark: '#8f1b12'},
  casefile: {paper: '#d8bc84', sheet: '#f5f0e3', desk: '#c9aa6e', ink: '#1d1b18', accent: '#27348b', accentDark: '#1b2566'},
  marker: {paper: '#eeece6', sheet: '#f8f7f3', desk: '#e2dfd7', ink: '#111111', accent: '#ffd400', accentDark: '#e0b800'},
};
type DirProps = {direction: Direction};
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

// ---------- marks ----------

/** A sheet of paper whose top-right corner folds down and shows a red back. t = 0 flat, 1 folded. */
export const FoldMark: React.FC<{size: number; t?: number; fold?: number; letter?: boolean; outline?: boolean; seed?: string}> = ({size: S, t = 1, fold = 0.34, letter = true, outline = false, seed = 'fm'}) => {
  const C = UB.folded; const c = S * fold * t; const k = S / 300;
  return (
    <div style={{position: 'relative', width: S, height: S}}>
      <div style={{position: 'absolute', inset: 0, clipPath: `polygon(0 0, ${S - c}px 0, ${S}px ${c}px, ${S}px ${S}px, 0 ${S}px)`}}>
        <PaperBg color={C.sheet} w={S} h={S} seed={seed} fibres={Math.round(14 + S / 26)} strength={0.9} />
      </div>
      <svg width={S} height={S} viewBox={`0 0 ${S} ${S}`} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
        {outline ? <polygon points={`0,0 ${S - c},0 ${S},${c} ${S},${S} 0,${S}`} fill="none" stroke={C.ink} strokeWidth={Math.max(2, 3 * k)} strokeLinejoin="round" /> : null}
        {letter ? <text x={S * 0.125} y={S * 0.87} fontFamily={uDisplay} fontSize={S * 0.78} fill={C.ink}>B</text> : null}
        {c > 1 ? <>
          <polygon points={`${S - c - 3 * k},${5 * k} ${S - 2 * k},${c + 6 * k} ${S - c - 3 * k},${c + 6 * k}`} fill="rgba(30,20,10,0.20)" />
          <polygon points={`${S - c},0 ${S},${c} ${S - c},${c}`} fill={C.accent} />
          <line x1={S - c} y1={0} x2={S} y2={c} stroke={C.accentDark} strokeWidth={Math.max(1, 1.5 * k)} />
        </> : null}
      </svg>
    </div>
  );
};

/** A round rubber stamp with slightly worn ink. */
export const StampMark: React.FC<{size: number; color?: string; wear?: number; seed?: number}> = ({size, color = UB.casefile.accent, wear = 1, seed = 7}) => {
  const id = 'st' + seed + Math.round(size);
  return (
    <svg width={size} height={size} viewBox="0 0 200 200" style={{display: 'block', overflow: 'visible'}}>
      <defs>
        <path id={id + 't'} d="M 39.3 128.3 A 67 67 0 1 1 160.7 128.3" />
        <path id={id + 'b'} d="M 16.5 100 A 83.5 83.5 0 0 0 183.5 100" />
        <filter id={id + 'w'} x="-5%" y="-5%" width="110%" height="110%">
          <feTurbulence type="fractalNoise" baseFrequency={0.11} numOctaves={3} seed={seed} result="n" />
          <feColorMatrix in="n" type="matrix" values={`0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  ${11 * wear} 0 0 0 ${1 - 3.5 * wear}`} result="ink" />
          <feComposite in="SourceGraphic" in2="ink" operator="in" />
        </filter>
      </defs>
      <g filter={wear > 0 ? `url(#${id}w)` : undefined} fill={color}>
        <circle cx={100} cy={100} r={95} fill="none" stroke={color} strokeWidth={6} />
        <circle cx={100} cy={100} r={87.5} fill="none" stroke={color} strokeWidth={1.6} />
        <circle cx={100} cy={100} r={59} fill="none" stroke={color} strokeWidth={2.6} />
        <text fontFamily={uCond} fontSize={20.5} letterSpacing={2.8}><textPath href={`#${id}t`} startOffset="50%" textAnchor="middle">{CHANNEL_NAME.toUpperCase()}</textPath></text>
        <text fontFamily={uCond} fontSize={12.2} letterSpacing={2.5}><textPath href={`#${id}b`} startOffset="50%" textAnchor="middle">THE STORY BEHIND THE STORY</textPath></text>
        <circle cx={25} cy={100} r={3.4} /><circle cx={175} cy={100} r={3.4} />
        <text x={100} y={131} textAnchor="middle" fontFamily={uCond} fontSize={84} letterSpacing={1}>{CHANNEL_MARK}</text>
      </g>
    </svg>
  );
};

/** The marker mark: the channel's letters in the condensed face on one highlighter stroke. */
// The mark is the brand and is the same in every video whatever its colour theme (owner, 2026-12-23): brand yellow,
// black letters, same shape. `flat` draws the stroke opaque for a dark frame or a photo (a highlighter cannot multiply onto black).
export const MarkerMark: React.FC<{size: number; reveal?: number; seed?: string; color?: string; ink?: string; flat?: boolean}> = ({size: S, reveal = 1, seed = 'mk', color = UB.marker.accent, ink = UB.marker.ink, flat}) => (
  <div style={{position: 'relative', width: S, height: S}}>
    <MarkerStroke w={S * 0.80} h={S * 0.50} color={color} seed={seed} reveal={reveal} style={{left: S * 0.10, top: S * 0.27, transform: 'rotate(-4deg)', ...(flat ? {mixBlendMode: 'normal'} : {})}} />
    <svg width={S} height={S} viewBox={`0 0 ${S} ${S}`} style={{position: 'absolute', inset: 0}}>
      <text x={S * 0.5} y={S * 0.705} textAnchor="middle" fontFamily={uCond} fontSize={S * 0.56} fill={ink} letterSpacing={S * 0.012}>{CHANNEL_MARK}</text>
    </svg>
  </div>
);

const Folder: React.FC<{w: number; h: number; top: number; tabX: number; tabW: number; tabH: number; seed: string}> = ({w, h, top, tabX, tabW, tabH, seed}) => {
  const C = UB.casefile; const r = tabH * 0.28; const s = tabH * 0.42;
  const d = `M 0 ${top} L ${tabX} ${top} L ${tabX + s} ${top - tabH + r} Q ${tabX + s + r * 0.5} ${top - tabH} ${tabX + s + r * 1.6} ${top - tabH} L ${tabX + tabW - s - r * 1.6} ${top - tabH} Q ${tabX + tabW - s - r * 0.5} ${top - tabH} ${tabX + tabW - s} ${top - tabH + r} L ${tabX + tabW} ${top} L ${w} ${top} L ${w} ${h} L 0 ${h} Z`;
  const id = 'fo' + seed;
  return (
    <>
      <svg width={w} height={h} style={{position: 'absolute', inset: 0}}><defs><clipPath id={id}><path d={d} /></clipPath></defs>
        <path d={d} fill="rgba(0,0,0,0.35)" transform={`translate(0 ${-h * 0.008})`} />
      </svg>
      <div style={{position: 'absolute', inset: 0, clipPath: `url(#${id})`}}><PaperBg color={C.paper} w={w} h={h} seed={seed} fibres={Math.round(w / 16)} /></div>
      <svg width={w} height={h} style={{position: 'absolute', inset: 0}}>
        <path d={d} fill="none" stroke="#fff3d6" strokeWidth={Math.max(1.5, w * 0.004)} opacity={0.55} />
      </svg>
    </>
  );
};

// ---------- avatar (800 x 800; reads at 98 px and in a circle) ----------

export const UBAvatar: React.FC<DirProps> = ({direction}) => {
  const ready = useLongformFonts();
  if (!ready) return null;
  if (direction === 'folded') return (
    <AbsoluteFill style={{background: '#171512'}}>
      <FoldMark size={800} fold={0.40} seed="av" />
    </AbsoluteFill>
  );
  if (direction === 'casefile') return (
    <AbsoluteFill style={{background: '#191714'}}>
      {/* a sheet of paper showing above the folder */}
      <div style={{position: 'absolute', left: 330, top: 160, width: 400, height: 300, background: UB.casefile.sheet, transform: 'rotate(2.2deg)'}} />
      <Folder w={800} h={800} top={222} tabX={130} tabW={320} tabH={92} seed="avf" />
      <div style={{position: 'absolute', left: 400 - 258, top: 502 - 258, transform: 'rotate(-9deg)', mixBlendMode: 'multiply'}}><StampMark size={516} wear={0.55} /></div>
    </AbsoluteFill>
  );
  return (
    <AbsoluteFill>
      <PaperBg color={UB.marker.paper} w={800} h={800} seed="avm" fibres={45} />
      <MarkerMark size={800} />
    </AbsoluteFill>
  );
};

// ---------- watermark (150 x 150, transparent) ----------

export const UBWatermark: React.FC<DirProps> = ({direction}) => {
  const ready = useLongformFonts();
  if (!ready) return null;
  if (direction === 'folded') return (
    <AbsoluteFill><div style={{position: 'absolute', left: 14, top: 14}}><FoldMark size={122} fold={0.36} outline seed="wm" /></div></AbsoluteFill>
  );
  if (direction === 'casefile') return (
    <AbsoluteFill>
      <div style={{position: 'absolute', left: 4, top: 4, width: 142, height: 142, borderRadius: 71, background: UB.casefile.paper, border: `2px solid ${UB.casefile.ink}`, boxSizing: 'border-box'}} />
      <div style={{position: 'absolute', left: 13, top: 13, transform: 'rotate(-9deg)'}}><StampMark size={124} wear={0} /></div>
    </AbsoluteFill>
  );
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', left: 5, top: 26, width: 140, height: 98, background: UB.marker.accent, transform: 'rotate(-4deg)'}} />
      <svg width={150} height={150} style={{position: 'absolute'}}><text x={75} y={108} textAnchor="middle" fontFamily={uCond} fontSize={86} fill={UB.marker.ink} letterSpacing={2}>{CHANNEL_MARK}</text></svg>
    </AbsoluteFill>
  );
};

// ---------- banner (2560 x 1440; everything that matters inside the centre 1546 x 423) ----------

const SideNotes: React.FC<{font: string; color: string; y: number; size?: number; spacing?: number; weight?: number}> = ({font, color, y, size = 27, spacing = 7, weight = 400}) => {
  const st: React.CSSProperties = {position: 'absolute', top: y, fontFamily: font, fontWeight: weight, fontSize: size, lineHeight: 1.75, letterSpacing: spacing, color, whiteSpace: 'nowrap'};
  return (
    <>
      <div style={{...st, left: 96}}>POWER · MONEY<br />SPORTS · FAME</div>
      <div style={{...st, right: 96, textAlign: 'right', marginRight: -spacing}}>REAL FOOTAGE<br />REAL DOCUMENTS</div>
    </>
  );
};

export const UBBanner: React.FC<DirProps> = ({direction}) => {
  const ready = useLongformFonts();
  if (!ready) return null;
  const W = 2560, H = 1440;
  if (direction === 'folded') {
    const C = UB.folded; const cw = 1470, ch = 384, cx = (W - cw) / 2, cy = (H - ch) / 2, f = 112;
    return (
      <AbsoluteFill>
        <PaperBg color={C.desk} w={W} h={H} seed="bf" fibres={200} />
        {/* creases of a sheet that was folded in three each way, kept outside the safe area */}
        <svg width={W} height={H} style={{position: 'absolute'}}>
          {[452, 988].map((y) => <g key={y}><line x1={0} x2={W} y1={y} y2={y} stroke="#5a4a30" strokeWidth={2} opacity={0.16} /><line x1={0} x2={W} y1={y + 3} y2={y + 3} stroke="#fff" strokeWidth={2} opacity={0.4} /></g>)}
          {[440, 2120].map((x) => <g key={x}><line y1={0} y2={H} x1={x} x2={x} stroke="#5a4a30" strokeWidth={2} opacity={0.16} /><line y1={0} y2={H} x1={x + 3} x2={x + 3} stroke="#fff" strokeWidth={2} opacity={0.4} /></g>)}
        </svg>
        <SideNotes font={uSerif} weight={600} color="rgba(27,25,22,0.7)" y={672} />
        {/* the sheet with the wordmark */}
        <div style={{position: 'absolute', left: cx, top: cy, width: cw, height: ch, filter: 'drop-shadow(5px 7px 0 rgba(40,28,10,0.14)) drop-shadow(12px 22px 26px rgba(40,28,10,0.20))'}}>
          <div style={{position: 'absolute', inset: 0, clipPath: `polygon(0 0, ${cw - f}px 0, ${cw}px ${f}px, ${cw}px ${ch}px, 0 ${ch}px)`}}>
            <PaperBg color={C.sheet} w={cw} h={ch} seed="bfs" fibres={70} strength={0.9} />
          </div>
          <svg width={cw} height={ch} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
            <polygon points={`${cw - f - 5},8 ${cw - 3},${f + 9} ${cw - f - 5},${f + 9}`} fill="rgba(30,20,10,0.20)" />
            <polygon points={`${cw - f},0 ${cw},${f} ${cw - f},${f}`} fill={C.accent} />
            </svg>
          <div style={{position: 'absolute', left: 0, right: 0, top: 50, height: 7, margin: '0 150px', background: C.ink}} />
          <div style={{position: 'absolute', left: 0, right: 0, top: 62, height: 2, margin: '0 150px', background: C.ink}} />
          <div style={{position: 'absolute', left: 0, right: 0, top: 68, textAlign: 'center', fontFamily: uDisplay, fontSize: 172, lineHeight: 1.1, color: C.ink, letterSpacing: -1.5, whiteSpace: 'nowrap'}}>{NAME}</div>
          <div style={{position: 'absolute', left: 150, right: 150, top: 268, height: 2, background: C.ink}} />
          <div style={{position: 'absolute', left: 0, right: 0, top: 288, textAlign: 'center', fontFamily: uSerif, fontStyle: 'italic', fontWeight: 600, fontSize: 45, color: C.ink, whiteSpace: 'nowrap'}}>{TAGLINE}</div>
        </div>
      </AbsoluteFill>
    );
  }
  if (direction === 'casefile') {
    const C = UB.casefile; const lw = 1090, lh = 330, lx = 530, ly = (H - lh) / 2;
    const tabs = ['POWER', 'MONEY', 'SPORTS', 'FAME'];
    return (
      <AbsoluteFill style={{background: '#191714'}}>
        {/* the back flap of the folder with four index tabs (TV area only) */}
        <PaperBg color={C.desk} w={W} h={H} seed="bcb" fibres={150} />
        {tabs.map((t, i) => (
          <div key={t} style={{position: 'absolute', left: 250 + i * 540, top: 196, width: 420, height: 120, background: C.sheet, borderRadius: '16px 16px 0 0', display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontFamily: uType, fontSize: 50, letterSpacing: 10, color: C.ink, boxShadow: '4px 0 0 rgba(0,0,0,0.12)'}}><span style={{marginTop: 10}}>{t}</span></div>
        ))}
        <div style={{position: 'absolute', left: 0, top: 300, width: W, height: H - 300, boxShadow: '0 -10px 22px rgba(40,25,0,0.28)'}}>
          <PaperBg color={C.paper} w={W} h={H - 300} seed="bcf" fibres={220} />
        </div>
        <div style={{position: 'absolute', left: 0, top: 300, width: W, height: 4, background: '#fff3d6', opacity: 0.5}} />
        <SideNotes font={uType} color="rgba(29,27,24,0.72)" y={674} size={28} spacing={5} />
        {/* the file label */}
        <div style={{position: 'absolute', left: lx, top: ly, width: lw, height: lh, background: C.sheet, borderRadius: 8, overflow: 'hidden', filter: 'drop-shadow(3px 4px 0 rgba(40,25,0,0.16)) drop-shadow(8px 14px 16px rgba(40,25,0,0.18))'}}>
          <PaperBg color={C.sheet} w={lw} h={lh} seed="bcl" fibres={50} strength={0.8} />
          <div style={{position: 'absolute', left: 0, top: 0, width: lw, height: 30, background: C.accent}} />
          <div style={{position: 'absolute', left: 56, top: 64, fontFamily: uType, fontSize: 26, letterSpacing: 8, color: 'rgba(29,27,24,0.6)'}}>FILE</div>
          <div style={{position: 'absolute', left: 54, top: 104, fontFamily: uType, fontSize: 98, lineHeight: 1.1, letterSpacing: 1, color: C.ink, whiteSpace: 'nowrap'}}>{CHANNEL_NAME.toUpperCase()}</div>
          <div style={{position: 'absolute', left: 56, right: 56, top: 226, height: 2, background: 'rgba(29,27,24,0.55)'}} />
          <div style={{position: 'absolute', left: 56, top: 250, fontFamily: uType, fontSize: 38, color: C.ink, whiteSpace: 'nowrap'}}>{TAGLINE}</div>
        </div>
        <div style={{position: 'absolute', left: 1632, top: 720 - 196, transform: 'rotate(-11deg)', mixBlendMode: 'multiply'}}><StampMark size={392} wear={0.75} seed={11} /></div>
      </AbsoluteFill>
    );
  }
  const C = UB.marker;
  return (
    <AbsoluteFill>
      <PaperBg color={C.paper} w={W} h={H} seed="bm" fibres={200} />
      <svg width={W} height={H} style={{position: 'absolute'}}>
        <rect x={96} y={420} width={W - 192} height={5} fill={C.ink} /><rect x={96} y={432} width={W - 192} height={1.5} fill={C.ink} />
        <rect x={96} y={1012} width={W - 192} height={1.5} fill={C.ink} /><rect x={96} y={1019} width={W - 192} height={5} fill={C.ink} />
      </svg>
      <SideNotes font={uSerif} weight={700} color={C.ink} y={672} />
      <MarkerLockup size={194} />
    </AbsoluteFill>
  );
};

/** YOUR CHANNEL in the condensed face, the second word on a highlighter stroke, tagline under it. Centred in its parent. */
export const MarkerLockup: React.FC<{size: number; reveal?: number; wordT?: number; tagT?: number; color?: string; ink?: string; hiInk?: string; flat?: boolean}> = ({size, reveal = 1, wordT = 1, tagT = 1, color, ink, hiInk, flat}) => {
  const C = {...UB.marker, accent: color || UB.marker.accent, ink: ink || UB.marker.ink};
  const ls = size * 0.012;
  const m = (text: string) => measureText({text, fontFamily: uCond, fontSize: size, fontWeight: '400', letterSpacing: `${ls}px`, validateFontIsLoaded: false}).width;
  const wB = m(WORD_1), wU = m(WORD_2) - ls, gap = 0.26 * size, total = wB + gap + wU;
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', left: '50%', top: '50%', width: total, height: size * 1.62, transform: 'translate(-50%, -50%)'}}>
        <MarkerStroke w={wU + size * 0.14} h={size * 0.98} color={C.accent} seed="lock" reveal={reveal} style={{left: wB + gap - size * 0.07, top: size * 0.10, transform: 'rotate(-1.5deg)', ...(flat ? {mixBlendMode: 'normal'} : {})}} />
        <div style={{position: 'absolute', left: 0, top: 0, fontFamily: uCond, fontSize: size, lineHeight: 1.18, color: C.ink, whiteSpace: 'nowrap', letterSpacing: ls,
          opacity: wordT, transform: `translateY(${(1 - wordT) * size * 0.12}px)`}}>
          <span style={{display: 'inline-block', width: wB + gap}}>{WORD_1}</span><span style={hiInk && reveal > 0.5 ? {color: hiInk} : undefined}>{WORD_2}</span>
        </div>
        <div style={{position: 'absolute', left: 0, right: 0, top: size * 1.27, textAlign: 'center', fontFamily: uSerif, fontStyle: 'italic', fontWeight: 600, fontSize: size * 0.215, color: C.ink, whiteSpace: 'nowrap', opacity: tagT}}>{TAGLINE}</div>
      </div>
    </AbsoluteFill>
  );
};

// ---------- end logo (90 frames at 30 fps, 1920 x 1080): the mark builds, then the wordmark settles ----------

export const UBEndLogo: React.FC<DirProps> = ({direction}) => {
  const ready = useLongformFonts();
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  if (!ready) return null;
  const W = 1920, H = 1080;
  const settle = (from: number) => spring({frame: f - from, fps, config: {damping: 200, mass: 0.7}});
  if (direction === 'folded') {
    const C = UB.folded;
    const sheetIn = interpolate(f, [0, 10], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
    const fold = spring({frame: f - 10, fps, config: {damping: 16, mass: 0.8, stiffness: 120}});
    const w = settle(34), tag = interpolate(f, [52, 66], [0, 1], clamp);
    return (
      <AbsoluteFill>
        <PaperBg color={C.paper} w={W} h={H} seed="ef" fibres={130} />
        <div style={{position: 'absolute', left: W / 2 - 150, top: 232, opacity: sheetIn, transform: `translateY(${(1 - sheetIn) * 26}px)`, filter: 'drop-shadow(4px 6px 0 rgba(40,28,10,0.14)) drop-shadow(10px 18px 20px rgba(40,28,10,0.20))'}}>
          <FoldMark size={300} t={fold} fold={0.36} seed="efm" />
        </div>
        <div style={{position: 'absolute', left: 0, right: 0, top: 582, textAlign: 'center', fontFamily: uDisplay, fontSize: 176, lineHeight: 1.1, color: C.ink, whiteSpace: 'nowrap',
          letterSpacing: interpolate(w, [0, 1], [10, -1]), opacity: interpolate(w, [0, 0.6], [0, 1], clamp), transform: `translateY(${(1 - w) * 22}px)`}}>{NAME}</div>
        <div style={{position: 'absolute', left: W / 2 - 400 * tag, width: 800 * tag, top: 796, height: 2, background: C.ink}} />
        <div style={{position: 'absolute', left: 0, right: 0, top: 822, textAlign: 'center', fontFamily: uSerif, fontStyle: 'italic', fontWeight: 600, fontSize: 50, color: C.ink, opacity: tag}}>{TAGLINE}</div>
      </AbsoluteFill>
    );
  }
  if (direction === 'casefile') {
    const C = UB.casefile;
    const land = 14;  // the frame the stamp hits the paper
    const drop = interpolate(f, [land - 6, land], [0, 1], {...clamp, easing: Easing.in(Easing.cubic)});
    const press = interpolate(f, [land, land + 2, land + 7], [0.94, 0.985, 1], clamp);
    const scale = f < land ? interpolate(drop, [0, 1], [1.75, 0.94]) : press;
    const jolt = f >= land && f < land + 5 ? [3, -2, 1.5, -1, 0][f - land] : 0;
    const w = settle(30);
    const typed = Math.round(interpolate(f, [50, 74], [0, TAGLINE.length], clamp));
    return (
      <AbsoluteFill>
        <div style={{position: 'absolute', inset: -8, transform: `translateY(${jolt}px)`}}><PaperBg color={C.paper} w={W + 16} h={H + 16} seed="ec" fibres={150} /></div>
        <div style={{position: 'absolute', left: W / 2 - 200, top: 150, opacity: interpolate(drop, [0, 0.35], [0, 1], clamp), transform: `rotate(-9deg) scale(${scale})`, mixBlendMode: 'multiply'}}>
          <StampMark size={400} wear={0.7} seed={11} />
        </div>
        <div style={{position: 'absolute', left: 0, right: 0, top: 618, textAlign: 'center', fontFamily: uType, fontSize: 136, lineHeight: 1.1, color: C.ink, whiteSpace: 'nowrap', letterSpacing: interpolate(w, [0, 1], [16, 2]),
          opacity: interpolate(w, [0, 0.6], [0, 1], clamp), transform: `translateY(${(1 - w) * 20}px)`}}>{CHANNEL_NAME.toUpperCase()}</div>
        <div style={{position: 'absolute', left: 0, right: 0, top: 800, textAlign: 'center', fontFamily: uType, fontSize: 48, color: C.ink, whiteSpace: 'pre'}}>
          <span>{TAGLINE.slice(0, typed)}</span><span style={{opacity: 0}}>{TAGLINE.slice(typed)}</span>
        </div>
      </AbsoluteFill>
    );
  }
  const reveal = interpolate(f, [8, 30], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  return (
    <AbsoluteFill>
      <PaperBg color={UB.marker.paper} w={W} h={H} seed="em" fibres={130} />
      <MarkerLockup size={236} reveal={reveal} wordT={settle(26)} tagT={interpolate(f, [50, 64], [0, 1], clamp)} />
    </AbsoluteFill>
  );
};

// ---------- the marker brand inside the videos (owner's pick, 2026-12-23) ----------

/** Corner mark: the highlighter block with the channel's letters, small, bottom left. The stroke is drawn once when it appears. */
export const MarkerBug: React.FC<{size?: number; color?: string; colorDark?: string; ink?: string}> = ({size = 92, color, colorDark, ink}) => {
  const f = useCurrentFrame();
  const reveal = interpolate(f, [0, 12], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const C = {...UB.marker, accent: color || UB.marker.accent, accentDark: colorDark || (color ? color : UB.marker.accentDark), ink: ink || UB.marker.ink};
  return (
    <div style={{position: 'absolute', left: 36, bottom: 30, width: size, height: size * 0.7, filter: 'drop-shadow(0 2px 5px rgba(0,0,0,0.35))'}}>
      <div style={{position: 'absolute', left: 0, top: size * 0.03, width: size * reveal, height: size * 0.64, background: C.accent, transform: 'rotate(-4deg)', transformOrigin: '0 50%'}} />
      <div style={{position: 'absolute', left: 0, top: size * 0.33, width: size * reveal, height: size * 0.09, background: C.accentDark, opacity: 0.55, transform: 'rotate(-4deg)', transformOrigin: '0 50%'}} />
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: size * 0.7, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: uCond, fontSize: size * 0.56, lineHeight: 1, color: C.ink, letterSpacing: size * 0.012,
        opacity: interpolate(f, [8, 14], [0, 1], clamp)}}>{CHANNEL_MARK}</div>
    </div>
  );
};

/** End logo, 2.8 s (84 frames at 30 fps): the wordmark settles, the highlighter stroke is drawn live under the second word, the tagline follows. */
export const MARKER_STING_FRAMES = 84;
export const MarkerSting: React.FC<{color?: string; paper?: string; ink?: string; hiInk?: string; dark?: boolean}> = ({color, paper, ink, hiInk, dark}) => {
  const ready = useLongformFonts();
  const f = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  if (!ready) return null;
  const word = spring({frame: f - 3, fps, config: {damping: 200, mass: 0.7}});
  const reveal = interpolate(f, [12, 30], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  return (
    <AbsoluteFill style={{opacity: interpolate(f, [0, 5], [0, 1], clamp)}}>
      {dark ? <AbsoluteFill style={{background: paper || '#0e0d0c'}} /> : <PaperBg color={paper || UB.marker.paper} w={width} h={height} seed="em" fibres={130} />}
      <MarkerLockup size={236 * (width / 1920)} reveal={reveal} wordT={word} tagT={interpolate(f, [36, 48], [0, 1], clamp)} color={color} ink={ink} hiInk={hiInk} flat={dark} />
    </AbsoluteFill>
  );
};

// ---------- thumbnail in each look ----------

const THUMB_DEFAULT: Record<Direction, {paper: 'cream' | 'grey'; accent: string}> = {
  folded: {paper: 'cream', accent: UB.folded.accent},
  casefile: {paper: 'cream', accent: '#2340c7'},
  marker: {paper: 'grey', accent: UB.marker.accent},
};
export type UBThumbProps = Partial<PrintThumbProps> & {direction: Direction; words: string};
export const UBThumb: React.FC<UBThumbProps> = (p) => {
  const d = THUMB_DEFAULT[p.direction] || THUMB_DEFAULT.folded;
  return <PrintThumb {...p} words={p.words} layout={p.layout || 'right'} paper={p.paper || d.paper} accent={p.accent || d.accent} direction={p.direction} />;
};

// ---------- registration: one fragment for Root.tsx ----------

const thumbDemo: UBThumbProps = {direction: 'folded', words: 'The *full* story', layout: 'right'};
const printDemo: PrintThumbProps = {words: 'The *full* story', layout: 'right', accent: UB.folded.accent, paper: 'cream'};
export const LongformBrandCompositions = (
  <>
    <Composition id="UBAvatar" component={UBAvatar as any} durationInFrames={1} fps={30} width={800} height={800} defaultProps={{direction: 'folded'}} />
    <Composition id="UBBanner" component={UBBanner as any} durationInFrames={1} fps={30} width={2560} height={1440} defaultProps={{direction: 'folded'}} />
    <Composition id="UBWatermark" component={UBWatermark as any} durationInFrames={1} fps={30} width={150} height={150} defaultProps={{direction: 'folded'}} />
    <Composition id="UBEndLogo" component={UBEndLogo as any} durationInFrames={90} fps={30} width={1920} height={1080} defaultProps={{direction: 'folded'}} />
    <Composition id="UBThumb" component={UBThumb as any} durationInFrames={1} fps={30} width={1280} height={720} defaultProps={thumbDemo} />
    <Composition id="PrintThumb" component={PrintThumb as any} durationInFrames={1} fps={30} width={1280} height={720} defaultProps={printDemo} />
  </>
);
