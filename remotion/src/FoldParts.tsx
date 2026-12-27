// Small helpers shared by FoldCrate and FoldTorch. FoldStrip does not use this file.
import React from 'react';
import {Audio, Easing, Sequence, interpolate, random, staticFile} from 'remotion';
import {Media, PrintedLine} from './FoldStrip';
import type {FLine, FMedia, FPalette, FRect, FoldStripProps, VideoMode} from './FoldStrip';

export const CL = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
export const file = (p: string) => (/^(https?:|data:)/.test(p) ? p : staticFile(p));
export const sinD = (a: number) => Math.sin((a * Math.PI) / 180);
export const cosD = (a: number) => Math.cos((a * Math.PI) / 180);
export const rnd = (k: string, a: number, b: number) => a + random(k) * (b - a);
/** Mix two #rrggbb colours; returns #rrggbb, so it can be mixed again. */
export const mixHex = (a: string, b: string, t: number) => { const h = (s: string) => [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16)); const x = h(a), y = h(b); return '#' + x.map((v, i) => Math.round(v + (y[i] - v) * t).toString(16).padStart(2, '0')).join(''); };
export const bump = (t: number, a: number, b: number) => (t <= a || t >= b ? 0 : Math.sin((Math.PI * (t - a)) / (b - a)));

/** Voice, music with volume keys (0 is allowed) and placed sounds: the same props as FoldStrip. */
export const FoldAudio: React.FC<{audio?: FoldStripProps['audio']}> = ({audio}) => { const mv = audio?.musicVolume; return <>
  {audio?.voice ? <Audio src={file(audio.voice)} volume={audio.voiceVolume ?? 1} /> : null}
  {audio?.music ? <Audio src={file(audio.music)} volume={(x) => (Array.isArray(mv) ? (mv.length === 1 ? mv[0].volume : interpolate(x, mv.map((k) => k.frame), mv.map((k) => k.volume), CL)) : mv ?? 0.12)} /> : null}
  {(audio?.sfx || []).map((s, i) => <Sequence key={i} from={s.at} layout="none"><Audio src={file(s.src)} volume={s.volume ?? 0.5} /></Sequence>)}
</>; };

/** The opening clip while the object closes: started early enough that its next frame is frame 0. */
export const leadIn = (m: FMedia, frames: number): FMedia => (m.type === 'video' ? {...m, trimBefore: (m.trimBefore || 0) - Math.round(frames * (m.playbackRate || 1))} : m);
/** Error text when the opening clip has no room for the lead-in, else null. */
export const leadInFault = (m: FMedia | undefined, frames: number) => { const need = Math.ceil(frames * (m?.playbackRate || 1)); return m?.type === 'video' && (m.trimBefore || 0) < need ? `the opening clip needs trimBefore of ${need} or more, so that the closing can lead into frame 0` : null; };

// ------------------------------------------------------------------------------------------------ loop through: the ending without a refold
/** The opening picture. The engine draws it on the first sheet and again on the last one, from this one description. */
export type LoopFill = FRect & {media: FMedia; lines?: FLine[]; focus?: [number, number]; zoomRate?: number};
/** hold: frames after frame 0 in which the opening picture stays full before the pull back starts (default LOOP_HOLD). */
export type FoldLoop = {fill: LoopFill; pullBack?: number; pushIn?: number; hold?: number};
/** Remotion lays a caller's props over the defaultProps in Root.tsx, whose refold (marked `fallback`) must give way to a loop. */
export const endingOf = <R extends {fallback?: boolean}>(p: {refold?: R; loop?: unknown}): R | undefined => (p.loop && p.refold?.fallback ? undefined : p.refold);
export const LOOP_HOLD = 6; // frames on either side of the join in which only the slow zoom moves
/** The 9:16 part of the picture that fills the frame at the join. The 6 px margin keeps its edges out. */
export const loopView = (q: LoopFill): FRect => { const m = 6, aw = q.w - 2 * m, ah = q.h - 2 * m, w = Math.min(aw, (ah * 9) / 16), h = (w * 16) / 9, [fx, fy] = q.focus || [0.5, 0.5]; return {x: q.x + m + (aw - w) * fx, y: q.y + m + (ah - h) * fy, w, h}; };
/** 1 = the picture fills the frame, 0 = the normal view. */
export const loopAmount = (f: number, D: number, loop?: FoldLoop) => { if (!loop) return 0; const e = {...CL, easing: Easing.inOut(Easing.cubic)}, a = loop.pullBack ?? 36, b = loop.pushIn ?? 40;
  return f < D / 2 ? interpolate(f, [Math.max(LOOP_HOLD, loop.hold ?? 0), a], [1, 0], e) : interpolate(f, [D - b, D - LOOP_HOLD], [0, 1], e); };
/** The picture and its lines, in the px of the sheet it lies on. lf = frames since frame 0: negative on the last sheet, so that it runs up to 0.
 *  lead = frames for which the last sheet is in view. The zoom is one straight line through the join, about the middle of the view. */
export const LoopPicture: React.FC<{q: LoopFill; lf: number; lead: number; start: number; mode?: VideoMode; pal: FPalette; fonts: NonNullable<FoldStripProps['fonts']>; font?: string; children?: React.ReactNode}> = ({q, lf, lead, start, mode = 'live', pal, fonts, font, children}) => { const v = loopView(q), z = 1 + ((q.zoomRate ?? 0.024) * (lf + lead)) / 30;
  return <div style={{position: 'absolute', left: 0, top: 0, width: q.w, height: q.h, overflow: 'hidden', background: '#0d0b07'}}>
    <div style={{position: 'absolute', inset: 0, transformOrigin: `${v.x + v.w / 2 - q.x}px ${v.y + v.h / 2 - q.y}px`, transform: `scale(${z})`}}><Media m={{...(lf < 0 ? leadIn(q.media, lead) : q.media), zoom: [1, 1]}} clock={0} len={1} mode={mode} startFrame={start} /></div>
    <div style={{position: 'absolute', left: -q.x, top: -q.y, width: q.x + q.w, height: q.y + q.h}}>{[true, false].map((sh) => (q.lines || []).map((l, i) => <PrintedLine key={i + String(sh)} l={font ? {font, ...l} : l} f={lf} pal={pal} fonts={fonts} shadeOnly={sh} />))}</div>
    {children}
  </div>; };
export const boxesMeet = (a: FRect, b: FRect) => a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
/** About where a printed line and its soft shade lie. */
export const lineBox = (l: FLine): FRect => { const s = l.size || (l.big ? 160 : 62), w = l.text.length * s * 0.5, pad = l.shade ? s : 0, x = l.x - (l.align === 'center' ? w / 2 : l.align === 'right' ? w : 0); return {x: x - pad, y: l.y - s - pad, w: w + 2 * pad, h: s * 1.2 + 2 * pad}; };
/** Faults that both engines share. room = the sheet area the picture may use; opens = first fold; settled = the last fold is at rest; lead = frames the last sheet is in view. */
export const loopFaults = (loop: FoldLoop, D: number, room: FRect, opens: number, settled: number, lead: number, hasRefold: boolean): string[] => { const bad: string[] = [], q = loop.fill, a = loop.pullBack ?? 36, b = loop.pushIn ?? 40;
  if (hasRefold) bad.push('give either refold or loop, not both');
  if (!q || !q.media?.src || [q.x, q.y, q.w, q.h].some((n) => typeof n !== 'number')) { bad.push('loop.fill needs x, y, w, h and media: the opening picture'); return bad; }
  if (q.x < room.x || q.y < room.y || q.x + q.w > room.x + room.w + 0.5 || q.y + q.h > room.y + room.h + 0.5) bad.push(`loop.fill must lie inside x ${room.x}-${Math.floor(room.x + room.w)}, y ${room.y}-${Math.floor(room.y + room.h)}`);
  if (q.focus && (q.focus.length !== 2 || q.focus.some((n) => !(n >= 0 && n <= 1)))) bad.push('loop.fill.focus is two numbers from 0 to 1 (across, down)');
  if (q.media.zoom) bad.push('loop.fill.media.zoom is not used: the zoom has to run straight through the join, set loop.fill.zoomRate instead');
  if (q.zoomRate != null && !(q.zoomRate > 0 && q.zoomRate <= 0.08)) bad.push('loop.fill.zoomRate must be above 0 and at most 0.08 (part of the size per second)');
  if (a < 24 || b < 24) bad.push('loop.pullBack and loop.pushIn need 24 frames or more');
  if ((loop.hold ?? 0) > a - 20) bad.push('loop.hold must end 20 frames or more before loop.pullBack');
  if (opens < a) bad.push(`the first fold opens at ${opens}, before the camera has pulled back (frame ${a})`);
  if (D - b < settled) bad.push(`the camera starts to push in at ${D - b}, before the last fold has come to rest (frame ${settled})`);
  if (q.media.type === 'video') { const need = Math.ceil(lead * (q.media.playbackRate || 1)); if ((q.media.trimBefore || 0) < need) bad.push(`the clip in loop.fill needs trimBefore of ${need} or more: the last sheet shows the ${lead} frames that lead into frame 0`); }
  (q.lines || []).forEach((l) => { if (l.at > 0 && l.at < 10) bad.push(`loop.fill line "${l.text}" appears at ${l.at}: use 0 (there at both ends) or 10 and later`); });
  return bad; };
