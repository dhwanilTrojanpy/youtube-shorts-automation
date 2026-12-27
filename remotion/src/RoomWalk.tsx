// RoomWalk: one unbroken walk through yellow rooms built in code (three.js). Words and pictures are part of the rooms.
// 1080 x 1920, 30 fps. All words, timings, pictures, colours and the length come from the props JSON (types in roomWalkCore.ts):
//   Used for whole Shorts since 26 December 2026: long corridors, a mood arc, flicker, a wall that sinks, words that swap, a tape track and a toy car (FOLD_ENGINE.md).
//   durationInFrames, seed, height (ceiling, m), supersample (1 to 2), colors {...COLORS below}
//   camera {fov, height, smooth, turnSmooth, turnLead, centre [x, y] of the view in px, pitch [[frame, degrees]]}
//   track {half, width}: the tape line on the carpet; it follows the camera's own route
//   rooms[]: {id, left, right, length, light, tint, exit {side, at, width, height, door}, keys [[frame, metres walked in this room]],
//             openings[], words[], pictures[], decor[]}
//   words[]: {on: wall | carpet | door | sign | ceiling, lines, read [from, to], side, at, y, width, height, color, board, showAt (door and wall: one frame per line;
//             below 0 in the first room = in its copy at the end of the walk)}
//   pictures[]: {on: wall | doorway, side, at, y, width, height, src (under public/), credit, label, tint, focus [x, y]}
// Metres; `at` is u (left to right) on a front wall and f (forward) on a side wall, the carpet and the ceiling.
// The last room leads into a copy of the first, moved by one fixed step, so frame D is frame 0. Every value is a pure function of the frame.
import React, {useEffect, useLayoutEffect, useMemo, useState} from 'react';
import {AbsoluteFill, Composition, staticFile, useCurrentFrame, useDelayRender} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {Built, Cam, H, Layout, Opening, Picture, Pose, RoomDef, RoomWalkProps, Decor, SAFE, Side, Strip, TH, V2, V3, W, Word, cameraAt, checkRoomWalk, distAt, doorAngle, flickerAt, layout, moodAt, stripAt, place, roomHeight, wallA, wallDirs, wallLen, wallPoint} from './roomWalkCore';

const COLORS = {
  wall: '#f0cb58', stripe: '#e9bd43', motif: '#fbe49a', trim: '#fbf1d6', carpet: '#c4a273', ceiling: '#f4ecd8', grid: '#d9cdb0',
  tape: '#fffaf0', kerb: '#d5452c', ink: '#4a2418', sign: '#fff6de', card: '#c08f57', cone: '#ee6a2c',
};
type Colors = typeof COLORS;
const FACE = 'RoomWalkSign';

// ---------- seeded noise ----------
const rng = (seed: number) => () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const hash = (x: number, y: number) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
const soft = (x: number, y: number) => {
  const i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, u = a * a * (3 - 2 * a), v = b * b * (3 - 2 * b);
  return (hash(i, j) * (1 - u) + hash(i + 1, j) * u) * (1 - v) + (hash(i, j + 1) * (1 - u) + hash(i + 1, j + 1) * u) * v;
};

// ---------- textures, all drawn here ----------
const canvas = (w: number, h: number): [HTMLCanvasElement, CanvasRenderingContext2D] => { const c = document.createElement('canvas'); c.width = Math.round(w); c.height = Math.round(h); return [c, c.getContext('2d')!]; };
const texture = (c: HTMLCanvasElement, repeat = false) => {
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter;
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
};
const speckle = (g: CanvasRenderingContext2D, w: number, h: number, amount: number, seed: number) => {
  const r = rng(seed), d = g.getImageData(0, 0, w, h);
  for (let i = 0; i < d.data.length; i += 4) { const n = (r() - 0.5) * amount; d.data[i] += n; d.data[i + 1] += n; d.data[i + 2] += n; }
  g.putImageData(d, 0, 0);
};
// our own paper: pairs of waving ribbons that meet and part, a four-leaf sprig in every eye. One tile is 0.44 x 0.66 m.
const PAPER: V2 = [0.44, 0.66];
const wallpaper = (c: Colors, seed: number) => {
  const w = 768, h = 1152, [cv, g] = canvas(w, h);
  g.fillStyle = c.wall; g.fillRect(0, 0, w, h);
  const wave = (x0: number, sg: number, y: number) => x0 + sg * w * 0.21 * Math.cos((y / h) * Math.PI * 2);
  const ribbon = (x0: number, sg: number, lw: number, col: string) => { g.strokeStyle = col; g.lineWidth = lw; g.beginPath(); for (let y = -20; y <= h + 20; y += 6) g.lineTo(wave(x0, sg, y), y); g.stroke(); };
  for (const x0 of [-w / 2, 0, w / 2, w, w * 1.5]) { const sg = Math.round(x0 / (w / 2)) % 2 ? -1 : 1; ribbon(x0 + w * 0.25, sg, 58, c.stripe); ribbon(x0 + w * 0.25, sg, 9, c.motif); }
  const sprig = (x: number, y: number, s: number) => {
    g.save(); g.translate(x, y); g.scale(s, s); g.fillStyle = c.motif;
    for (let i = 0; i < 4; i++) { g.save(); g.rotate((i * Math.PI) / 2); g.beginPath(); g.moveTo(0, -12); g.quadraticCurveTo(38, -52, 0, i % 2 ? -92 : -124); g.quadraticCurveTo(-38, -52, 0, -12); g.fill(); g.restore(); }
    g.fillStyle = c.kerb; g.globalAlpha = 0.55; g.beginPath(); g.arc(0, 0, 11, 0, 7); g.fill(); g.restore();
  };
  for (const [x, y] of [[0, 0], [w, 0], [0, h], [w, h], [w / 2, h / 2]]) sprig(x, y, 1);
  for (const [x, y] of [[0, h / 2], [w, h / 2], [w / 2, 0], [w / 2, h]]) sprig(x, y, 0.42);
  speckle(g, w, h, 9, seed + 1);
  return texture(cv, true);
};
const CARPET = 1.6;
const carpetTex = (c: Colors, seed: number) => {
  const n = 1024, [cv, g] = canvas(n, n), r = rng(seed + 2);
  g.fillStyle = c.carpet; g.fillRect(0, 0, n, n);
  for (let i = 0; i < 90; i++) { const x = r() * n, y = r() * n, s = 60 + r() * 150; for (const ox of [-n, 0, n]) for (const oy of [-n, 0, n]) { const q = g.createRadialGradient(x + ox, y + oy, 0, x + ox, y + oy, s); const col = i % 2 ? '90,62,30' : '255,236,200'; q.addColorStop(0, `rgba(${col},.07)`); q.addColorStop(1, `rgba(${col},0)`); g.fillStyle = q; g.fillRect(x + ox - s, y + oy - s, s * 2, s * 2); } }
  for (let i = 0; i < 52000; i++) { g.fillStyle = r() > 0.5 ? 'rgba(84,56,26,.20)' : 'rgba(255,238,205,.22)'; g.fillRect(r() * n, r() * n, 2 + r() * 3, 1.5 + r() * 2); }
  speckle(g, n, n, 22, seed + 3);
  return texture(cv, true);
};
const TILE = 0.6;
const ceilingTex = (c: Colors, seed: number) => {
  const n = 1024, k = n / 2, [cv, g] = canvas(n, n), r = rng(seed + 4);
  g.fillStyle = c.ceiling; g.fillRect(0, 0, n, n);
  for (let i = 0; i < 3800; i++) { g.fillStyle = `rgba(120,98,60,${0.1 + r() * 0.22})`; g.beginPath(); g.ellipse(r() * n, r() * n, 1 + r() * 2.6, 1 + r() * 1.3, r() * 3, 0, 7); g.fill(); }
  for (let i = 0; i <= 2; i++) for (const v of [0, 1]) { const a = i * k; g.fillStyle = 'rgba(110,88,50,.30)'; v ? g.fillRect(a - 17, 0, 34, n) : g.fillRect(0, a - 17, n, 34); g.fillStyle = c.trim; v ? g.fillRect(a - 12, 0, 24, n) : g.fillRect(0, a - 12, n, 24); }
  return texture(cv, true);
};
const lampTex = () => {
  const w = 512, h = 1024, [cv, g] = canvas(w, h);
  g.fillStyle = '#e8ddbf'; g.fillRect(0, 0, w, h);
  const q = g.createLinearGradient(0, 0, w, 0);
  [[0, '#fff3cf'], [0.27, '#ffffff'], [0.5, '#fff8e2'], [0.73, '#ffffff'], [1, '#fff3cf']].forEach(([a, col]) => q.addColorStop(a as number, col as string));
  g.fillStyle = q; g.fillRect(24, 24, w - 48, h - 48);
  g.strokeStyle = 'rgba(190,160,95,.16)'; g.lineWidth = 2;
  for (let i = 24; i < h; i += 25) { g.beginPath(); g.moveTo(24, i); g.lineTo(w - 24, i); g.stroke(); }
  for (let i = 24; i < w; i += 25) { g.beginPath(); g.moveTo(i, 24); g.lineTo(i, h - 24); g.stroke(); }
  return texture(cv);
};
const cardTex = (c: Colors, seed: number) => {
  const n = 512, [cv, g] = canvas(n, n);
  g.fillStyle = c.card; g.fillRect(0, 0, n, n);
  for (let i = 0; i < n; i += 9) { g.fillStyle = `rgba(80,45,12,${0.04 + 0.05 * hash(i, 3)})`; g.fillRect(i, 0, 4, n); }
  g.fillStyle = 'rgba(247,226,178,.72)'; g.fillRect(n * 0.4, 0, n * 0.2, n);
  g.strokeStyle = 'rgba(70,40,14,.6)'; g.lineWidth = 7; g.strokeRect(3, 3, n - 6, n - 6);
  g.fillStyle = 'rgba(70,40,14,.55)'; g.fillRect(48, 392, 100, 10); g.fillRect(48, 414, 70, 10);
  speckle(g, n, n, 14, seed + 5);
  return texture(cv);
};
const shadeTex = () => { const [cv, g] = canvas(256, 256), q = g.createRadialGradient(128, 128, 30, 128, 128, 126); q.addColorStop(0, 'rgba(58,34,10,.55)'); q.addColorStop(0.55, 'rgba(58,34,10,.28)'); q.addColorStop(1, 'rgba(58,34,10,0)'); g.fillStyle = q; g.fillRect(0, 0, 256, 256); return texture(cv); };

// every line is set as wide as the block; the lines share its height in proportion
const setLines = (g: CanvasRenderingContext2D, w: Word, x: number, y: number, bw: number, bh: number, ink: string, paint: (draw: (dx: number, dy: number) => void, color: string) => void, only?: number) => {
  const upper = w.lines.map((l) => (typeof l === 'string' ? {text: l, color: undefined, share: 1} : l)).map((l) => ({share: l.share || 1, text: l.text.toUpperCase(), color: l.color || w.color || ink}));
  g.textBaseline = 'alphabetic'; g.textAlign = 'left'; g.font = `400px ${FACE}`;
  const m = upper.map((l) => { const q = g.measureText(l.text); return {l: q.actualBoundingBoxLeft, w: q.actualBoundingBoxLeft + q.actualBoundingBoxRight, a: q.actualBoundingBoxAscent, h: q.actualBoundingBoxAscent + q.actualBoundingBoxDescent}; });
  const gap = upper.length > 1 ? bh * 0.055 : 0, nat = m.map((q, i) => (upper[i].share * q.h) / q.w), sum = nat.reduce((a, b) => a + b, 0);
  let top = y;
  upper.forEach((l, i) => {
    const lh = ((bh - gap * (upper.length - 1)) * nat[i]) / sum, sx = (bw * l.share) / m[i].w, x0 = x + (bw * (1 - l.share)) / 2, sy = lh / m[i].h, t0 = top;
    if (only === undefined || only === i) paint((dx, dy) => { g.save(); g.translate(x0 + dx + m[i].l * sx, t0 + dy + m[i].a * sy); g.scale(sx, sy); g.fillText(l.text, 0, 0); g.restore(); }, l.color);
    top += lh + gap;
  });
};
const wear = (g: CanvasRenderingContext2D, w: number, h: number, seed: number, much: number) => {
  const r = rng(seed);
  g.globalCompositeOperation = 'destination-out';
  for (let i = 0; i < much; i++) { g.fillStyle = `rgba(0,0,0,${0.12 + r() * 0.35})`; g.beginPath(); g.ellipse(r() * w, r() * h, 1 + r() * 5, 1 + r() * 2.4, r() * 3, 0, 7); g.fill(); }
  g.globalCompositeOperation = 'source-over';
};
const PAD = 0.04; // clear edge round painted words, as a share of the width
const wordTex = (w: Word, c: Colors, seed: number, only?: number) => {
  const cw = 1536, k = cw / w.width, pad = PAD * cw, ch = w.height * k, [cv, g] = canvas(cw + pad * 2, ch + pad * 2);
  if (w.on === 'carpet' && w.plain) {
    setLines(g, w, pad, pad, cw, ch, c.ink, (draw, col) => { g.fillStyle = col; g.globalAlpha = 0.9; draw(0, 0); g.globalAlpha = 1; });
    wear(g, cv.width, cv.height, seed, 2600);
  } else if (w.on === 'carpet') {
    setLines(g, w, pad, pad, cw, ch, c.tape, (draw, col) => { g.fillStyle = 'rgba(70,42,14,.38)'; draw(7, 9); g.fillStyle = col; draw(0, 0); });
    // the seams of the tape strips
    g.globalCompositeOperation = 'source-atop'; g.fillStyle = 'rgba(120,88,48,.20)';
    for (let i = 0; i < 40; i++) g.fillRect(0, (i * cv.height) / 26 + 9 * hash(i, 1), cv.width, 3);
    g.globalCompositeOperation = 'source-over';
    wear(g, cv.width, cv.height, seed, 500);
  } else if (w.on === 'ceiling') {
    setLines(g, w, pad, pad, cw, ch, c.ink, (draw, col) => { g.fillStyle = col; draw(0, 0); });
  } else {
    setLines(g, w, pad, pad, cw, ch, c.ink, (draw, col) => { g.fillStyle = c.trim; draw(13, 13); draw(7, 7); g.fillStyle = col; draw(0, 0); }, only);
    wear(g, cv.width, cv.height, seed, 900);
  }
  return texture(cv);
};
const doorTex = (d: {color: string}, dw: number, dh: number, c: Colors) => {
  const k = 1000 / dw, [cv, g] = canvas(1000, dh * k);
  g.fillStyle = d.color; g.fillRect(0, 0, cv.width, cv.height);
  for (let i = 0; i < 150; i++) { g.fillStyle = `rgba(${i % 2 ? '255,255,255' : '0,20,24'},.035)`; g.fillRect(hash(i, 9) * 1000, 0, 2 + hash(i, 4) * 16, cv.height); }
  g.lineWidth = 9; g.strokeStyle = 'rgba(0,20,24,.35)'; g.strokeRect(50, 50, 900, cv.height - 100); g.strokeStyle = 'rgba(255,255,255,.22)'; g.lineWidth = 4; g.strokeRect(57, 57, 900, cv.height - 100);
  return texture(cv);
};
const doorLineTex = (w: Word, line: number, c: Colors) => {
  const k = 1100 / w.width, pad = PAD * 1100, [cv, g] = canvas(1100 + pad * 2, w.height * k + pad * 2);
  setLines(g, w, pad, pad, 1100, w.height * k, c.sign, (draw, col) => { g.fillStyle = 'rgba(0,24,28,.45)'; draw(8, 10); g.fillStyle = col; draw(0, 0); }, line);
  return texture(cv);
};
const signTex = (w: Word, c: Colors, bw: number, bh: number) => {
  const k = 1500 / bw, [cv, g] = canvas(1500, bh * k), h = cv.height;
  g.fillStyle = w.board || c.sign; g.fillRect(0, 0, 1500, h);
  g.fillStyle = c.kerb; const sq = 1500 / 30;
  for (let i = 0; i < 30; i++) { g.globalAlpha = i % 2 ? 1 : 0; g.fillRect(i * sq, 0, sq, sq * 0.8); g.fillRect((29 - i) * sq, h - sq * 0.8, sq, sq * 0.8); }
  g.globalAlpha = 1; g.strokeStyle = 'rgba(80,40,14,.35)'; g.lineWidth = 8; g.strokeRect(4, 4, 1492, h - 8);
  const ww = w.width * k, wh = w.height * k;
  setLines(g, w, (1500 - ww) / 2, (h - wh) / 2, ww, wh, c.kerb, (draw, col) => { g.fillStyle = 'rgba(74,36,24,.9)'; draw(8, 8); g.fillStyle = col; draw(0, 0); });
  return texture(cv);
};
// a picture is an image path cut to the frame, or a marked placeholder; the credit strip is part of the print
const pictureTex = (p: Picture, img: HTMLImageElement | undefined) => {
  const w = 1200, h = Math.round((w * p.height) / p.width), em = p.creditSize ? (p.creditSize * w) / p.width : 0, strip = p.credit === '' ? 0 : Math.round(em ? em * (0.4 + 1.2 * (p.credit || '').split('\n').length + (p.title ? 1.35 : 0)) : w * 0.085), [cv, g] = canvas(w, h);
  if (p.draw === 'stain') {
    // a water mark: brown rings that hang down from the ceiling
    const d = g.createImageData(w, h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const u = x / w, n = 0.5 * soft(u * 5, 3) + 0.3 * soft(u * 13, 7) + 0.2 * soft(u * 31, 11), side = Math.min(1, Math.min(u, 1 - u) * 5), low = h * (0.16 + 0.8 * n) * side, q = low - y - 26 * soft(x / 40, y / 40);
      const a = q < 0 ? 0 : Math.min(1, q / 9) * (0.26 + 0.34 * Math.exp(-q / 16) + 0.16 * Math.exp(-(((q - 90) / 14) ** 2))) * (0.8 + 0.4 * soft(x / 60, y / 90)), i = (y * w + x) * 4;
      d.data[i] = 104; d.data[i + 1] = 66; d.data[i + 2] = 24; d.data[i + 3] = 255 * Math.min(0.85, a);
    }
    g.putImageData(d, 0, 0);
    return texture(cv);
  }
  if (p.draw === 'label') { /* only the credit strip */ } else if (p.draw) {
    const t = p.text || [], bar = 104, sans = '"Helvetica Neue", Helvetica, sans-serif';
    g.fillStyle = '#fdfcf6'; g.fillRect(0, 0, w, h); g.fillStyle = '#c9c6bb'; g.fillRect(0, 0, w, bar);
    ['#a9a598', '#a9a598', '#a9a598'].forEach((col, i) => { g.fillStyle = col; g.beginPath(); g.arc(46 + i * 44, bar / 2, 14, 0, 7); g.fill(); });
    g.fillStyle = '#fff'; g.fillRect(186, 20, w - 216, bar - 40); g.textBaseline = 'middle'; g.fillStyle = '#3a372f'; g.font = `500 44px ${sans}`;
    if (p.draw === 'page') {
      g.fillText(t[0] || '', 206, bar / 2 + 2);
      g.fillStyle = '#2a2720'; g.font = `700 112px ${sans}`; g.fillText(t[1] || '', 50, bar + 104);
      const y = bar + 200;
      const bh = h - strip - y - 30; g.strokeStyle = '#8c887b'; g.lineWidth = 6; g.fillStyle = '#ece8d9'; g.fillRect(50, y, w - 100, bh); g.strokeRect(50, y, w - 100, bh);
      g.fillStyle = '#b8412c'; g.font = `700 ${Math.min(150, bh * 0.4)}px ${sans}`; g.textAlign = 'center'; g.fillText(t[3] || '', w / 2, y + bh / 2); g.textAlign = 'left';
    } else {
      // a search box: text[0] typed so far, text[1] the answer
      const y = bar + (h - bar) * 0.3; g.fillText('Search', 206, bar / 2 + 2); g.fillStyle = '#fff'; g.strokeStyle = '#8c887b'; g.lineWidth = 7; g.beginPath(); g.roundRect(50, y - 85, w - 100, 170, 85); g.fill(); g.stroke();
      g.fillStyle = '#2a2720'; g.font = `600 96px ${sans}`; g.fillText(t[0] || '', 120, y + 5); if (!t[1]) g.fillRect(130 + g.measureText(t[0] || '').width, y - 52, 8, 104);
      if (t[1]) { g.fillStyle = '#b8412c'; g.font = `${h * 0.27}px ${FACE}`; const mw = g.measureText(t[1]).width; if (mw > w * 0.8) g.font = `${(h * 0.27 * w * 0.8) / mw}px ${FACE}`; g.textAlign = 'center'; g.fillText(t[1], w / 2, bar + (h - bar) * 0.72); g.textAlign = 'left'; }
    }
  } else {
  g.fillStyle = p.tint || '#8fb0a8'; g.fillRect(0, 0, w, h);
  if (img) {
    const s = Math.max(w / img.naturalWidth, (h - strip) / img.naturalHeight), iw = img.naturalWidth * s, ih = img.naturalHeight * s, [fx, fy] = p.focus || [0.5, 0.5];
    g.save(); g.beginPath(); g.rect(0, 0, w, h - strip); g.clip(); g.imageSmoothingQuality = 'high'; g.drawImage(img, (w - iw) * fx, (h - strip - ih) * fy, iw, ih); g.restore();
  } else {
    g.strokeStyle = 'rgba(255,255,255,.35)'; g.lineWidth = 6; g.beginPath(); g.moveTo(0, 0); g.lineTo(w, h - strip); g.moveTo(w, 0); g.lineTo(0, h - strip); g.stroke();
    g.fillStyle = p.tint || '#8fb0a8'; g.fillRect(w * 0.16, h * 0.38, w * 0.68, h * 0.2);
    g.fillStyle = '#fff'; g.font = `${w * 0.24}px ${FACE}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(p.label || 'PHOTO', w / 2, h * 0.485);
  }
  }
  if (!strip) return texture(cv);
  g.fillStyle = 'rgb(38,24,14)'; g.fillRect(0, h - strip, w, strip);
  g.fillStyle = '#fff6e0'; g.textBaseline = 'middle'; g.textAlign = 'left'; let fs = em || strip * 0.6; g.font = `600 ${fs}px "Avenir Next", Helvetica, sans-serif`;
  const rows = (p.credit || '').split('\n'), tw = Math.max(...rows.map((q) => g.measureText(q).width)); if (tw > w * 0.96) { if (em) console.warn(`RoomWalk: credit "${p.credit}" is wider than its picture and was made smaller`); fs *= (w * 0.96) / tw; g.font = `600 ${fs}px "Avenir Next", Helvetica, sans-serif`; }
  rows.forEach((q, i) => g.fillText(q, w * 0.02, em ? h - em * (0.8 + 1.2 * (rows.length - 1 - i)) : h - strip / 2));
  if (p.title) { g.fillStyle = '#ffd86b'; g.font = `700 ${em * 1.02}px "Avenir Next", Helvetica, sans-serif`; g.fillText(p.title, w * 0.02, h - em * (0.95 + 1.2 * rows.length)); }
  return texture(cv);
};

// ---------- light, worked out once per corner point ----------
type Lit = (p: V3, n: V3) => number; // p is (u, y, f)
const lightOf = (r: Built, top: number): Lit => ([u, y, f], [nu, ny, nf]) => {
  let e = ny < -0.5 ? 0.72 : 0.67;
  for (const [lu, lf] of r.lamps) {
    const a = lu - u, b = top - y, c = lf - f, d2 = a * a + b * b + c * c, d = Math.sqrt(d2) + 1e-4;
    if (ny < -0.5) e += 0.3 * Math.exp(-Math.hypot(a, c * 0.7) / 0.55) + 0.1 * Math.exp(-Math.hypot(a, c) / 1.6);
    else e += (2.5 * Math.max(0, b / d) * (0.25 + 0.75 * Math.max(0, (nu * a + ny * b + nf * c) / d))) / (d2 + 1.4);
  }
  const edge = (x: number, s: number, k: number) => 1 - k * Math.exp(-Math.max(0, x) / s);
  if (Math.abs(ny) < 0.5) e *= edge(y, 0.16, 0.2) * edge(top - y, 0.22, 0.2);
  if (Math.abs(nf) < 0.5) e *= edge(r.length - f, 0.24, 0.16) * edge(f, 0.24, 0.16);
  if (Math.abs(nu) < 0.5) e *= edge(r.right - u, 0.24, 0.16) * edge(u + r.left, 0.24, 0.16);
  e *= 0.965 + 0.07 * soft(u * 0.9 + r.index * 7.3, (y + f) * 0.9);
  return Math.min(1.06, e) * r.light;
};
// shade goes towards amber, never towards grey
const warm = (l: number): V3 => [l ** 1.15, l ** 1.45, l ** 2.05];
class Mesh {
  pos: number[] = []; uv: number[] = []; col: number[] = []; idx: number[] = [];
  constructor(public tint = new THREE.Color(1, 1, 1)) {}
  grid(as: number[], bs: number[], at: (a: number, b: number) => V3, uv: (a: number, b: number) => V2, lit: (p: V3) => number, skip?: (a: number, b: number) => boolean) {
    const base = this.pos.length / 3;
    for (const b of bs) for (const a of as) { const p = at(a, b), l = warm(lit(p)); this.pos.push(p[0], p[1], -p[2]); this.uv.push(...uv(a, b)); this.col.push(l[0] * this.tint.r, l[1] * this.tint.g, l[2] * this.tint.b); }
    for (let j = 0; j < bs.length - 1; j++) for (let i = 0; i < as.length - 1; i++) {
      if (skip && skip((as[i] + as[i + 1]) / 2, (bs[j] + bs[j + 1]) / 2)) continue;
      const a = base + j * as.length + i, b = a + as.length; this.idx.push(a, a + 1, b, b, a + 1, b + 1);
    }
  }
  // a box in room space: from corner to corner
  box(lo: V3, hi: V3, lit: Lit, k = 1) {
    const ax = [0, 1, 2];
    for (const n of ax) for (const s of [0, 1]) {
      const [i, j] = ax.filter((q) => q !== n), nn: V3 = [0, 0, 0]; nn[n] = s ? 1 : -1;
      const face = n === 1 ? (s ? 1.04 : 0.8) : n === 0 ? 0.96 : 1;
      this.grid(steps(lo[i], hi[i], 0.4), steps(lo[j], hi[j], 0.4), (a, b) => { const p: V3 = [0, 0, 0]; p[n] = s ? hi[n] : lo[n]; p[i] = a; p[j] = b; return p; },
        (a, b) => [(a - lo[i]) / (hi[i] - lo[i]), (b - lo[j]) / (hi[j] - lo[j])], (p) => lit(p, nn) * k * face);
    }
  }
  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(this.uv, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(this.col, 3)); g.setIndex(this.idx);
    return g;
  }
}
const steps = (a: number, b: number, d: number, extra: number[] = []) => {
  const n = Math.max(1, Math.ceil((b - a) / d)), out = [...extra.filter((x) => x > a && x < b)];
  for (let i = 0; i <= n; i++) out.push(a + ((b - a) * i) / n);
  return out.sort((x, y) => x - y).filter((x, i, q) => !i || x - q[i - 1] > 1e-5);
};

type Mats = Record<'paper' | 'carpet' | 'ceiling' | 'trim' | 'lamp' | 'card' | 'shade' | 'tape' | 'dark', THREE.Material>;
type Part = {geo: THREE.BufferGeometry; mat: keyof Mats | THREE.Material; order?: number; drop?: boolean; showAt?: number; pivot?: V3; swing?: [number, number][]; nail?: V2};
const buildRoom = (r: Built, top: number, c: Colors): Part[] => {
  const lit = lightOf(r, top), tint = new THREE.Color(r.tint || '#ffffff');
  let paper = new Mesh(tint), trim = new Mesh(new THREE.Color(c.trim)); const falling: Part[] = [];
  const carpet = new Mesh(), ceil = new Mesh(), lamp = new Mesh(), card = new Mesh(), shade = new Mesh();
  const near = (l: number) => [0.05, 0.14, 0.3, l - 0.3, l - 0.14, l - 0.05];
  (['front', 'left', 'right', 'back'] as Side[]).forEach((s) => {
    const len = wallLen(r, s), n2 = wallDirs(s).normal, n: V3 = [n2[0], 0, n2[1]];
    const cuts = r.cuts.filter((o) => o.side === s).map((o) => ({o, a0: wallA(r, s, o.at || 0) - o.width / 2, a1: wallA(r, s, o.at || 0) + o.width / 2}));
    const drops = s === 'front' && !!r.def?.exit.drop; if (drops) cuts.length = 0;
    const as = steps(0, len, 0.22, [...near(len), ...cuts.flatMap((q) => [q.a0, q.a1])]), ys = steps(0, top, 0.22, [...near(top), ...cuts.map((q) => q.o.height)]);
    const at = (out: number) => (a: number, y: number): V3 => { const p = wallPoint(r, s, a, out); return [p[0], y, p[1]]; };
    const kept: [Mesh, Mesh] = [paper, trim]; if (drops) { paper = new Mesh(tint); trim = new Mesh(new THREE.Color(c.trim)); }
    paper.grid(as, ys, at(0), (a, y) => [(a - len / 2) / PAPER[0], y / PAPER[1]], (p) => lit(p, n), (a, y) => cuts.some((q) => a > q.a0 && a < q.a1 && y < q.o.height));
    const slab = (a0: number, a1: number, y0: number, y1: number, inn: number, out: number, k = 1) => {
      const p = wallPoint(r, s, a0, -inn), q = wallPoint(r, s, a1, out);
      trim.box([Math.min(p[0], q[0]), y0, Math.min(p[1], q[1])], [Math.max(p[0], q[0]), y1, Math.max(p[1], q[1])], (v, m) => lit(v, Math.abs(m[1]) > 0.5 ? m : n), k);
    };
    // skirting board, then the frame and the inner faces of every opening
    let from = 0;
    [...cuts].sort((a, b) => a.a0 - b.a0).concat([{o: null as any, a0: len, a1: len}]).forEach((q) => { if (q.a0 - 0.09 > from) { slab(from, q.a0 - (q.o ? 0.09 : 0), 0, 0.13, 0.018, 0); slab(from, q.a0 - (q.o ? 0.09 : 0), 0.13, 0.145, 0.01, 0, 0.9); } from = q.a1 + 0.09; });
    if (drops) { falling.push({geo: paper.build(), mat: 'paper', drop: true}, {geo: trim.build(), mat: 'trim', drop: true}); [paper, trim] = kept; const f0 = r.length; carpet.grid(steps(-r.left, r.right, 0.25), [f0, f0 + TH], (u, f) => [u, 0, f], (u, f) => [u / CARPET, f / CARPET], (v) => lit(v, [0, 1, 0]) * 0.9); ceil.grid([-r.left, r.right], [f0, f0 + TH], (u, f) => [u, top, f], () => [0.1, 0.1], (v) => lit(v, [0, -1, 0])); for (const u of [-r.left, r.right]) paper.grid([f0, f0 + TH], steps(0, top, 0.3), (f, y) => [u, y, f], (f, y) => [(f - f0) / PAPER[0], y / PAPER[1]], (v) => lit(v, [u > 0 ? -1 : 1, 0, 0])); }
    cuts.forEach(({o, a0, a1}) => {
      if (o.bare) return;
      slab(a0 - 0.09, a0, 0, o.height + 0.09, 0.028, 0); slab(a1, a1 + 0.09, 0, o.height + 0.09, 0.028, 0); slab(a0, a1, o.height, o.height + 0.09, 0.028, 0, 0.98);
      const d = o.depth ?? TH;
      if (d > 0) {
        slab(a0 - 0.012, a0 + 0.004, 0, o.height, 0, d, 0.9); slab(a1 - 0.004, a1 + 0.012, 0, o.height, 0, d, 0.9); slab(a0, a1, o.height - 0.004, o.height + 0.012, 0, d, 0.8);
        const p = wallPoint(r, s, a0, 0), q = wallPoint(r, s, a1, d), lo = [Math.min(p[0], q[0]), Math.min(p[1], q[1])], hi = [Math.max(p[0], q[0]), Math.max(p[1], q[1])];
        carpet.grid(steps(lo[0], hi[0], 0.25), steps(lo[1], hi[1], 0.12), (u, f) => [u, 0, f], (u, f) => [u / CARPET, f / CARPET], (v) => lit(v, [0, 1, 0]) * 0.9);
      }
    });
  });
  const us = steps(-r.left, r.right, 0.25, near(r.left + r.right).map((x) => x - r.left)), fs = steps(0, r.length, 0.25, near(r.length));
  carpet.grid(us, fs, (u, f) => [u, 0, f], (u, f) => [u / CARPET, f / CARPET], (p) => lit(p, [0, 1, 0]));
  const mid = (r.right - r.left) / 2;
  ceil.grid(us, fs, (u, f) => [u, top, f], (u, f) => [(u - mid + TILE / 2) / (TILE * 2), f / (TILE * 2)], (p) => lit(p, [0, -1, 0]));
  r.lamps.forEach(([u, f]) => { const f0 = Math.round((f - 0.6) / TILE) * TILE; lamp.grid([u - 0.29, u + 0.29], [f0 + 0.01, f0 + 1.19], (a, b) => [a, top - 0.006, b], (a, b) => [(a - u) / 0.58 + 0.5, (b - f0) / 1.2], () => Math.min(1, 0.985 + 0.02 * r.light)); });
  const cones: Part[] = [...falling];
  (r.def?.decor || []).forEach((d, i) => {
    if (d.kind === 'drip') return;
    if (d.kind === 'flag') {
      const h = d.size || 0.55, m = new Mesh(new THREE.Color(c.trim)), fw = h * 0.5, fh = h * 0.36; m.box([d.u - 0.008, 0, d.f - 0.008], [d.u + 0.008, h, d.f + 0.008], () => 0.95);
      for (let a = 0; a < 5; a++) for (let b = 0; b < 4; b++) { m.tint = new THREE.Color((a + b) % 2 ? '#2b1c14' : '#fffaf0'); m.grid([d.u + (a * fw) / 5, d.u + ((a + 1) * fw) / 5], [h - fh + (b * fh) / 4, h - fh + ((b + 1) * fh) / 4], (x, y) => [x, y, d.f + 0.02 * Math.sin((x - d.u) * 18)], () => [0, 0], () => 1); }
      cones.push({geo: m.build(), mat: 'trim', showAt: d.showAt, pivot: [d.u, 0, -d.f]});
    } else if (d.kind === 'boxes') {
      const s = d.size || 0.45, put = (u: number, y: number, f: number, w: number, h: number, l: number, turn: number, k: number) => {
        const m = new Mesh(), t = (turn * Math.PI) / 180; m.box([-w / 2, 0, -l / 2], [w / 2, h, l / 2], (_p, n) => lit([u, y + h / 2, f], n) * k * (n[1] > 0.5 ? 1.08 : n[0] ? 0.8 : 0.95));
        for (let q = 0; q < m.pos.length; q += 3) { const a = m.pos[q], b = -m.pos[q + 2]; m.pos[q] = u + a * Math.cos(t) + b * Math.sin(t); m.pos[q + 1] += y; m.pos[q + 2] = -(f - a * Math.sin(t) + b * Math.cos(t)); }
        const base = card.pos.length / 3; card.pos.push(...m.pos); card.uv.push(...m.uv); card.col.push(...m.col); card.idx.push(...m.idx.map((x) => x + base));
      };
      put(d.u, 0, d.f, s, s * 0.8, s, d.turn || 0, 1); put(d.u + 0.03, s * 0.8, d.f - 0.02, s * 0.8, s * 0.55, s * 0.72, (d.turn || 0) - 17, 1.02);
      shade.grid([d.u - s * 1.05, d.u + s * 1.05], [d.f - s * 1.05, d.f + s * 1.05], (a, b) => [a, 0.003, b], (a, b) => [(a - d.u) / (s * 2.1) + 0.5, (b - d.f) / (s * 2.1) + 0.5], () => 1);
    } else {
      const s = d.size || 0.2, l = lit([d.u, 0.1, d.f], [0, 1, 0]), m = new Mesh(new THREE.Color(c.cone));
      const ring = (r0: number, r1: number, y0: number, y1: number, k: number) => m.grid(steps(0, 6.2832, 0.27), [0, 1], (a, b) => [d.u + Math.cos(a) * (r0 + (r1 - r0) * b), y0 + (y1 - y0) * b, d.f + Math.sin(a) * (r0 + (r1 - r0) * b)], () => [0, 0], (p) => l * k * (0.86 + 0.16 * ((p[0] - d.u) / s)));
      m.box([d.u - s * 0.42, 0, d.f - s * 0.42], [d.u + s * 0.42, s * 0.07, d.f + s * 0.42], () => l * 0.92);
      ring(s * 0.32, s * 0.225, s * 0.07, s * 0.4, 1); m.tint = new THREE.Color(c.tape); ring(s * 0.225, s * 0.145, s * 0.4, s * 0.68, 1); m.tint = new THREE.Color(c.cone); ring(s * 0.145, s * 0.06, s * 0.68, s, 1); ring(s * 0.06, 0, s, s, 1.05);
      cones.push({geo: m.build(), mat: 'trim', showAt: d.showAt, pivot: [d.u, 0, -d.f]});
      if (d.showAt === undefined) shade.grid([d.u - s * 0.8, d.u + s * 0.8], [d.f - s * 0.8, d.f + s * 0.8], (a, b) => [a, 0.003 + i * 1e-4, b], (a, b) => [(a - d.u) / (s * 1.6) + 0.5, (b - d.f) / (s * 1.6) + 0.5], () => 1);
    }
  });
  const out: Part[] = [{geo: paper.build(), mat: 'paper'}, {geo: carpet.build(), mat: 'carpet'}, {geo: ceil.build(), mat: 'ceiling'}, {geo: trim.build(), mat: 'trim'}, {geo: lamp.build(), mat: 'lamp'}, ...cones];
  if (card.idx.length) out.push({geo: card.build(), mat: 'card'});
  if (shade.idx.length) out.push({geo: shade.build(), mat: 'shade', order: 1});
  return out;
};
// a flat thing on a wall, the floor or the ceiling, lit like the surface behind it
const flat = (r: Built, top: number, on: 'wall' | 'carpet' | 'ceiling', s: Side, at: number, y: number, w: number, h: number, off: number) => {
  const m = new Mesh(), lit = lightOf(r, top), as = steps(-w / 2, w / 2, 0.25), bs = steps(-h / 2, h / 2, 0.25), uv = (a: number, b: number): V2 => [a / w + 0.5, b / h + 0.5];
  if (on === 'wall') { const c = wallA(r, s, at), n = wallDirs(s).normal; m.grid(as, bs, (a, b) => { const p = wallPoint(r, s, c + a, -off); return [p[0], y + b, p[1]]; }, uv, (p) => lit(p, [n[0], 0, n[1]])); }
  else if (on === 'carpet') m.grid(as, bs, (a, b) => [a, off, at + b], uv, (p) => lit(p, [0, 1, 0]));
  else m.grid(as, bs, (a, b) => [a, top - off, at - b], uv, () => 1);
  return m.build();
};

// the tape line: two white tapes along the camera's own route, red and white kerb where it bends, gaps for words on the carpet
const buildTrack = (p: RoomWalkProps, L: Layout, c: Colors): Part[] => {
  const half = p.track?.half ?? 0.42, tw = p.track?.width ?? 0.05, raw: V2[] = [];
  for (let t = 0; t <= L.D + 0.5; t += 0.5) { const q = cameraAt(p, L, t); raw.push([q.x, q.z]); }
  const even: {p: V2; s: number}[] = []; let s = 0, next = 0; const ds = 0.04;
  for (let i = 1; i < raw.length; i++) { const d = Math.hypot(raw[i][0] - raw[i - 1][0], raw[i][1] - raw[i - 1][1]); while (next <= s + d && d > 0) { const q = (next - s) / d; even.push({p: [raw[i - 1][0] + (raw[i][0] - raw[i - 1][0]) * q, raw[i - 1][1] + (raw[i][1] - raw[i - 1][1]) * q], s: next}); next += ds; } s += d; }
  const dir = even.map((_, i) => { const a = even[Math.max(0, i - 4)].p, b = even[Math.min(even.length - 1, i + 4)].p; return Math.atan2(b[1] - a[1], b[0] - a[0]); });
  const words = p.rooms.flatMap((r, i) => (r.words || []).filter((w) => w.on === 'carpet').map((w) => ({c: place(L.main[i].pose, 0, w.at ?? r.length / 2), h: w.height / 2 + 0.16})));
  const gap = (q: V2) => words.some((w) => Math.hypot(q[0] - w.c[0], q[1] - w.c[1]) < w.h);
  const lit = (q: V2) => { for (const [r, ps] of [...L.main.map((r) => [r, r.pose] as const), [L.main[0], L.T] as const]) { const dx = q[0] - ps.x, dz = q[1] - ps.z, u = dx * Math.cos(ps.h) + dz * Math.sin(ps.h), f = dx * Math.sin(ps.h) - dz * Math.cos(ps.h); if (u >= -r.left - TH && u <= r.right + TH && f >= -0.01 && f <= r.length + TH) return lightOf(r, r.top)([u, 0, f], [0, 1, 0]); } return 0.9; };
  const m = new Mesh(), white = new THREE.Color(c.tape), red = new THREE.Color(c.kerb);
  const strip = (i: number, a: number, b: number, col: THREE.Color, y: number, a2 = a, b2 = b) => {
    const P = (j: number, o: number): V2 => [even[j].p[0] - Math.sin(dir[j]) * o, even[j].p[1] + Math.cos(dir[j]) * o], base = m.pos.length / 3;
    for (const [j, o] of [[i, a], [i, b], [i + 1, a2], [i + 1, b2]] as V2[]) { const q = P(j, o), l = warm(lit(q)); m.pos.push(q[0], y, q[1]); m.uv.push(0, 0); m.col.push(l[0] * col.r, l[1] * col.g, l[2] * col.b); }
    m.idx.push(base, base + 1, base + 2, base + 2, base + 1, base + 3);
  };
  const kerb = (i: number) => { const a = Math.max(0, i - 8), b = Math.min(dir.length - 1, i + 8); return 0.11 * THREE.MathUtils.smoothstep(Math.abs(dir[b] - dir[a]) / (ds * (b - a)), 0.12, 0.5); };
  for (let i = 0; i < even.length - 1; i++) {
    if (gap(even[i].p)) { if (i && !gap(even[i - 1].p) || !gap(even[i + 1].p)) for (let k = 0; k < 14; k++) strip(i, -half + (k * half) / 7, -half + ((k + 1) * half) / 7, k % 2 ? white : red, 0.005); continue; }
    const kw = kerb(i), k2 = kerb(i + 1);
    strip(i, -half - tw / 2, -half + tw / 2, white, 0.004); strip(i, half - tw / 2, half + tw / 2, white, 0.004);
    if (kw > 0.004 || k2 > 0.004) { const col = Math.floor(even[i].s / 0.2) % 2 ? red : white; strip(i, -half - tw / 2 - kw, -half - tw / 2 + 0.006, col, 0.005, -half - tw / 2 - k2); strip(i, half + tw / 2 - 0.006, half + tw / 2 + kw, col, 0.005, half + tw / 2 - 0.006, half + tw / 2 + k2); }
  }
  return [{geo: m.build(), mat: 'tape', order: 1}];
};

// a race track that is rolled out on a carpet: two white tapes, red and white kerb in the bends, a roll at the moving end
const STEP = 0.04;
type Laid = {def: Strip; room: Built; n: number; pts: V2[]; dir: number[]; geos: THREE.BufferGeometry[]; line?: THREE.BufferGeometry};
const buildStrip = (t: Strip, L: Layout, c: Colors): Laid => {
  const curve = new THREE.CatmullRomCurve3(t.pts.map(([u, f]) => new THREE.Vector3(u, 0, f)), !!t.closed, 'centripetal'), len = curve.getLength(), n = Math.round(len / STEP), room = L.main[t.room], lit = lightOf(room, room.top);
  const pts = curve.getSpacedPoints(n).map((v) => [v.x, v.z] as V2), at = (i: number) => (t.closed ? pts[((i % n) + n) % n] : pts[Math.max(0, Math.min(n, i))]);
  const dir = pts.map((_, i) => { const a = at(i - 2), b = at(i + 2); return Math.atan2(b[1] - a[1], b[0] - a[0]); });
  const turnAt = (i: number) => { const a = at(i - 7), m = at(i), b = at(i + 7); let d = Math.atan2(b[1] - m[1], b[0] - m[0]) - Math.atan2(m[1] - a[1], m[0] - a[0]); d = Math.atan2(Math.sin(d), Math.cos(d)); return 0.09 * THREE.MathUtils.smoothstep(Math.abs(d) / (7 * STEP), 0.25, 0.8); };
  const m = new Mesh(), white = new THREE.Color(c.tape), red = new THREE.Color(c.kerb), h = t.half ?? 0.32, w = 0.045;
  const quad = (i: number, a: number, b: number, a2: number, b2: number, col: THREE.Color, y: number) => {
    const P = (j: number, o: number): V2 => [pts[j][0] - Math.sin(dir[j]) * o, pts[j][1] + Math.cos(dir[j]) * o], base = m.pos.length / 3;
    for (const [j, o] of [[i, a], [i, b], [i + 1, a2], [i + 1, b2]] as V2[]) { const q = P(j, o), l = warm(lit([q[0], 0, Math.max(0.9, q[1])], [0, 1, 0])); m.pos.push(q[0], y, -q[1]); m.uv.push(0, 0); m.col.push(l[0] * col.r, l[1] * col.g, l[2] * col.b); }
    m.idx.push(base, base + 1, base + 2, base + 2, base + 1, base + 3);
  };
  for (let i = 0; i < n; i++) {
    const k = turnAt(i), k2 = turnAt(i + 1), col = k + k2 > 0.01 && Math.floor((i * STEP) / 0.16) % 2 ? red : white;
    quad(i, -h - w, -h, -h - w, -h, white, 0.006); quad(i, h, h + w, h, h + w, white, 0.006);
    quad(i, -h - w - k, -h - w + 0.004, -h - w - k2, -h - w + 0.004, col, 0.007); quad(i, h + w - 0.004, h + w + k, h + w - 0.004, h + w + k2, col, 0.007);
  }
  const g = m.build(), geos = [0, 1, 2].map(() => { const q = new THREE.BufferGeometry(); q.setAttribute('position', g.getAttribute('position')); q.setAttribute('uv', g.getAttribute('uv')); q.setAttribute('color', g.getAttribute('color')); q.setIndex(g.getIndex()); return q; });
  let line: THREE.BufferGeometry | undefined;
  if (t.line !== undefined) {
    const b = new Mesh(), i = Math.round(t.line * n), q = pts[i], d = dir[i];
    for (let x = 0; x < 8; x++) for (let y = 0; y < 2; y++) { b.tint = new THREE.Color((x + y) % 2 ? '#2b1c14' : c.tape); const a0 = -h + (x * h) / 4, s0 = y * 0.08; b.grid([a0, a0 + h / 4], [s0, s0 + 0.08], (a, e) => [q[0] - Math.sin(d) * a + Math.cos(d) * e, 0.0065, q[1] + Math.cos(d) * a + Math.sin(d) * e], () => [0, 0], () => 0.97); }
    line = b.build();
  }
  return {def: t, room, n, pts, dir, geos, line};
};
const carGeo = (body: string) => {
  const m = new Mesh(new THREE.Color('#231a16')), on: Lit = () => 1, col = (x: string) => { m.tint = new THREE.Color(x); };
  for (const x of [-0.12, 0.12]) for (const z of [-0.115, 0.115]) { // wheels
    const ring = steps(0, Math.PI * 2, Math.PI / 16); m.grid(ring, [-0.026, 0.026], (a, b) => [x * 0.86 + b, 0.043 + 0.043 * Math.sin(a), z + 0.043 * Math.cos(a)], () => [0, 0], (p) => 1); col('#d9d2c2');
    for (const q of [-1, 1]) m.grid(ring, [0, 0.026], (a, b) => [x * 0.86 + q * 0.0265, 0.043 + b * Math.sin(a), z + b * Math.cos(a)], () => [0, 0], () => 0.9); col('#231a16');
  }
  // body: two loops of points joined, first the shell and then the cabin
  const loft = (rows: [number, number, number][], k: number) => { for (let i = 0; i < rows.length - 1; i++) { const [z0, y0, w0] = rows[i], [z1, y1, w1] = rows[i + 1]; m.grid([-1, 1], [0, 1], (a, b) => [a * (w0 + (w1 - w0) * b), y0 + (y1 - y0) * b, z0 + (z1 - z0) * b], () => [0, 0], () => k * (Math.abs(z1 - z0) > Math.abs(y1 - y0) ? 1.02 : 0.86)); } };
  const side = (rows: [number, number, number][], base: number, k: number) => { for (const q of [-1, 1]) for (let i = 0; i < rows.length - 1; i++) { const [z0, y0, w0] = rows[i], [z1, y1, w1] = rows[i + 1]; m.grid([0, 1], [0, 1], (a, b) => { const y = y0 + (y1 - y0) * a, w = w0 + (w1 - w0) * a; return [q * w, base + (y - base) * b, z0 + (z1 - z0) * a]; }, () => [0, 0], () => k * (q > 0 ? 0.88 : 0.78)); } };
  const shell: [number, number, number][] = [[-0.19, 0.035, 0.1], [-0.19, 0.095, 0.105], [-0.06, 0.105, 0.115], [0.08, 0.1, 0.115], [0.185, 0.07, 0.1], [0.2, 0.035, 0.095]];
  col(body); loft(shell, 1); side(shell, 0.03, 1);
  const cabin: [number, number, number][] = [[-0.12, 0.1, 0.095], [-0.075, 0.15, 0.075], [0.005, 0.15, 0.075], [0.075, 0.1, 0.095]];
  col('#35505a'); loft(cabin, 1); side(cabin, 0.1, 1); col(body); m.grid([-0.072, 0.072], [-0.07, 0], (a, b) => [a, 0.1515, b], () => [0, 0], () => 1.03);
  col('#fff6de'); for (const x of [-0.028, 0.014]) m.grid([x, x + 0.014], [0.082, 0.18], (a, b) => [a, 0.1005 - Math.max(0, b - 0.08) * 0.286 + 0.002, b], () => [0, 0], () => 1); m.box([-0.1, 0.135, -0.2], [0.1, 0.142, -0.165], on); m.box([-0.07, 0.09, -0.19], [-0.062, 0.137, -0.178], on, 0.8); m.box([0.062, 0.09, -0.19], [0.07, 0.137, -0.178], on, 0.8);
  col('#231a16'); m.box([0.05, 0.1, -0.11], [0.053, 0.34, -0.107], on);
  return m.build();
};
const Track: React.FC<{t: Laid; clock: number; copy: number; mats: Mats}> = ({t, clock, copy, mats}) => {
  const [a, b] = stripAt(t.def, clock), g = t.geos[copy], i0 = Math.round(a * t.n), i1 = Math.round(b * t.n), cars = t.def.cars || [];
  g.setDrawRange(i0 * 24, Math.max(0, i1 - i0) * 24);
  const body = useMemo(() => (t.def.cars || []).map((q) => carGeo(q.color || '#d5452c')), [t]);
  if (i1 <= i0) return null;
  const end = a > 0 && a < 1 ? i0 : b < 1 ? i1 : -1, h = t.def.half ?? 0.32, at = (s: number): [V2, number] => { const x = (((s % 1) + 1) % 1) * t.n, i = Math.floor(x), j = Math.min(t.n, i + 1), q = x - i; let d = t.dir[j] - t.dir[i]; d = Math.atan2(Math.sin(d), Math.cos(d)); return [[t.pts[i][0] + (t.pts[j][0] - t.pts[i][0]) * q, t.pts[i][1] + (t.pts[j][1] - t.pts[i][1]) * q], t.dir[i] + d * q]; };
  return (
    <group position={[t.room.pose.x, 0, t.room.pose.z]} rotation={[0, -t.room.pose.h, 0]}>
      <mesh geometry={g} material={mats.tape} renderOrder={1} frustumCulled={false} />
      {t.line && t.def.line! > a && t.def.line! < b ? <mesh geometry={t.line} material={mats.tape} renderOrder={2} frustumCulled={false} /> : null}
      {end >= 0 ? <group position={[t.pts[end][0], 0.075, -t.pts[end][1]]} rotation={[0, t.dir[end], 0]}>{[-h - 0.022, h + 0.022].map((z) => (
        // one roll of tape on each line
        <group key={z} position={[0, 0, z]} rotation={[Math.PI / 2, 0, 0]}>
          <mesh><cylinderGeometry args={[0.075, 0.075, 0.05, 40]} /><meshBasicMaterial {...grade()} color="#f3e6c8" /></mesh>
          <mesh><cylinderGeometry args={[0.045, 0.045, 0.056, 32]} /><meshBasicMaterial {...grade()} color="#b98a52" /></mesh>
          <mesh><cylinderGeometry args={[0.036, 0.036, 0.06, 32]} /><meshBasicMaterial {...grade()} color="#5b4027" /></mesh>
        </group>))}</group> : null}
      {cars.map((q, i) => {
        if (clock < q.from) return null;
        const [cp, cd] = at(q.start + q.laps * Math.min(1, (clock - q.from) / (q.to - q.from)));
        return (
          <group key={i} position={[cp[0], 0.008, -cp[1]]} rotation={[0, cd - Math.PI / 2, 0]} scale={1.25}>
            <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.001, 0]} material={mats.shade} renderOrder={2}><planeGeometry args={[0.36, 0.56]} /></mesh>
            <mesh geometry={body[i]} material={mats.trim} frustumCulled={false} />
          </group>
        );
      })}
    </group>
  );
};

// ---------- grade: one dim, muted state and one full state; keep = how much of its own colour a thing holds in the dim state ----------
const G = {mood: {value: 1}, gain: {value: 1}, sat: {value: 1}}, ONE = {value: 1};
const grade = (keep = 0, light: {value: number} = ONE) => ({
  customProgramCacheKey: () => 'roomwalk',
  onBeforeCompile: (sh: THREE.WebGLProgramParametersWithUniforms) => {
    Object.assign(sh.uniforms, {uMood: G.mood, uGain: G.gain, uSat: G.sat, uKeep: {value: keep}, uLight: light});
    sh.fragmentShader = 'uniform float uMood, uGain, uSat, uKeep, uLight;\n' + sh.fragmentShader.replace('#include <opaque_fragment>', `#include <opaque_fragment>
      { vec3 c = gl_FragColor.rgb * uLight; float k = max(uMood, uKeep), y = dot(c, vec3(0.2126, 0.7152, 0.0722));
        gl_FragColor.rgb = mix(y * vec3(1.05, 1.0, 0.8), c, mix(uSat, 1.0, k)) * mix(uGain, 1.0, k); }`);
  },
});
const basic = (o: THREE.MeshBasicMaterialParameters, keep = 0, light?: {value: number}) => Object.assign(new THREE.MeshBasicMaterial({side: THREE.DoubleSide, ...o}), grade(keep, light));

// ---------- the scene ----------
const CORD = 0.012;
const press = (at: number | undefined, clock: number, hide?: number, fade = 5): V2 => {
  const q = at === undefined ? 1 : Math.min(1, Math.max(0, (clock - at + 1) / fade)), out = hide === undefined ? 1 : Math.min(1, Math.max(0, 1 - (clock - hide) / 4));
  return [q * out, fade > 8 ? 1 : 1 + 0.1 * (1 - q) ** 2];
};
const Door: React.FC<{r: Built; clock: number; front: THREE.Material; back: THREE.Material; edge: THREE.Material; word?: Own['doorWord']}> = ({r, clock, front, back, edge, word}) => {
  const e = r.def!.exit, d = e.door!, g = d.hinge === 'left' ? -1 : 1, w = e.width - 0.02, h = e.height - 0.02;
  return (
    <group position={[(e.at ?? 0) + (g * e.width) / 2, 0, -(r.length + 0.03)]} rotation={[0, -g * doorAngle(r.def!, clock), 0]}>
      <mesh position={[(-g * w) / 2, h / 2 + 0.008, -0.022]} material={[edge, edge, edge, edge, front, back]}><boxGeometry args={[w, h, 0.044]} /></mesh>
      {word ? word.lines.map((t, i) => {
        // each line is pressed on like a sticker; without showAt it is there from the start
        const [q, s] = press(word.w.showAt?.[i], clock), pad = word.w.width * PAD * 2;
        return q > 0 ? <mesh key={`w${i}`} position={[(-g * w) / 2, word.w.y ?? 1.5, 0.003 + i * 0.001]} scale={[s, s, 1]} renderOrder={2}><planeGeometry args={[word.w.width + pad, word.w.height + pad]} /><meshBasicMaterial {...grade(0.35)} map={t} transparent depthWrite={false} opacity={q} /></mesh> : null;
      }) : null}
      {[1, -1].map((z) => <mesh key={z} position={[-g * (w - 0.1), 1.0, -0.022 + z * 0.055]} material={edge}><sphereGeometry args={[0.036, 24, 16]} /></mesh>)}
    </group>
  );
};
// a wall taken out: cut into upright panels that tip away from the viewer one after another and stay lying on the carpet
const slice = (g: THREE.BufferGeometry, x0: number, x1: number) => {
  const P = g.getAttribute('position'), U = g.getAttribute('uv'), C = g.getAttribute('color'), I = g.getIndex()!, out: number[][] = [];
  const v = (i: number) => [P.getX(i), P.getY(i), P.getZ(i), U.getX(i), U.getY(i), C.getX(i), C.getY(i), C.getZ(i)];
  const cut = (poly: number[][], x: number, sg: number) => { const r: number[][] = []; poly.forEach((a, i) => { const b = poly[(i + 1) % poly.length], da = sg * (a[0] - x), db = sg * (b[0] - x); if (da >= 0) r.push(a); if (da * db < 0) { const t = da / (da - db); r.push(a.map((q, k) => q + (b[k] - q) * t)); } }); return r; };
  for (let i = 0; i < I.count; i += 3) { const p = cut(cut([0, 1, 2].map((k) => v(I.getX(i + k))), x0, 1), x1, -1); for (let k = 1; k + 1 < p.length; k++) out.push(p[0], p[k], p[k + 1]); }
  const n = new THREE.BufferGeometry(), pack = (a: number, b: number) => new THREE.Float32BufferAttribute(out.flatMap((q) => q.slice(a, b)), b - a);
  n.setAttribute('position', pack(0, 3)); n.setAttribute('uv', pack(3, 5)); n.setAttribute('color', pack(5, 8));
  return n;
};
const Panels: React.FC<{r: Built; clock: number; parts: Part[]; mats: Mats; own: Own; light?: {value: number}}> = ({r, clock, parts, mats, own, light}) => {
  const e = r.def!.exit.drop!, xs = [-r.left, ...(e.panels || []), r.right], n = xs.length - 1, order = xs.slice(1).map((x, i) => Math.abs(x + xs[i])).map((d, _, a) => a.filter((q) => q > d + 0.01).length);
  const order2 = order.map((o, i) => o + order.slice(0, i).filter((q) => q === o).length), gap = Math.max(1, Math.round(e.frames * 0.17)), len = e.frames - gap * (n - 1);
  const cuts = useMemo(() => xs.slice(1).map((x1, i) => ({
    parts: parts.filter((q) => q.drop).map((q) => ({...q, geo: slice(q.geo, xs[i], x1)})), lines: own.wallLines.filter((l) => l.drop).map((l) => ({...l, geo: slice(l.geo, xs[i], x1)})),
  })), [parts, own]); // eslint-disable-line
  return <>{cuts.map((c, i) => {
    const t = Math.min(1, Math.max(0, (clock - e.at - order2[i] * gap) / len)), q = t < 0.8 ? (t / 0.8) ** 2.2 : 1 - 0.035 * Math.sin(((t - 0.8) / 0.2) * Math.PI), w = xs[i + 1] - xs[i];
    return (
      <group key={i} position={[0, 0.07 * q, -r.length]} rotation={[(-Math.PI / 2) * q, 0, 0]}><group position={[0, 0, r.length]}>
        <mesh position={[(xs[i] + xs[i + 1]) / 2, r.top / 2, -r.length - 0.034]}><boxGeometry args={[w - 0.012, r.top - 0.01, 0.055]} /><meshBasicMaterial {...grade(0, light)} color="#cdb98f" /></mesh>
        {c.parts.map((p, k) => <mesh key={k} geometry={p.geo} material={typeof p.mat === 'string' ? mats[p.mat] : p.mat} renderOrder={p.order || 0} frustumCulled={false} />)}
        {c.lines.map((l, k) => { const [o] = press(l.at, clock, l.hide, l.fade); return o > 0 ? <mesh key={`l${k}`} geometry={l.geo} renderOrder={l.order ?? 2} frustumCulled={false}><meshBasicMaterial {...grade(l.keep ?? 0.35, light)} map={l.tex} vertexColors transparent depthWrite={false} side={THREE.DoubleSide} opacity={o} /></mesh> : null; })}
      </group></group>
    );
  })}</>;
};
// a hung picture that is knocked at the given frames and settles again
const sway = (k: [number, number][], t: number) => k.reduce((a, [f, d]) => a + (t > f ? ((d * Math.PI) / 180) * Math.exp((f - t) / 24) * Math.sin(((t - f) * Math.PI * 2) / 34) : 0), 0);
// water falling from the ceiling: drop, ring, and a wet patch that grows
const Drip: React.FC<{d: Decor; top: number; clock: number}> = ({d, top, clock}) => {
  const from = d.showAt ?? 0, every = d.every ?? 26, t = clock - from;
  if (t < 0) return null;
  const n = Math.floor(t / every), q = t - n * every, fall = 20, y = top - 2.9 * (q / fall) ** 2, on = d.hideAt === undefined || from + n * every < d.hideAt, ring = q - fall, wet = Math.min(1, Math.max(0, (t - fall) / 90));
  const mat = (o: number, color: string) => <meshBasicMaterial {...grade(0.5)} color={color} transparent depthWrite={false} opacity={o} />;
  return (
    <group position={[d.u, 0, -d.f]}>
      {on && q < fall ? <mesh position={[0, Math.max(0.03, y), 0]} scale={[1, 2.4, 1]}><sphereGeometry args={[0.016, 16, 12]} />{mat(0.9, '#e9efe6')}</mesh> : null}
      {wet > 0 ? <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.004, 0]} scale={[1.5, 1, 1]} renderOrder={1}><circleGeometry args={[0.06 + 0.17 * Math.sqrt(wet), 40]} />{mat(0.3, '#2c1d0e')}</mesh> : null}
      {on && ring >= 0 ? <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.006, 0]} scale={[1.5, 1, 1]} renderOrder={2}><ringGeometry args={[0.03 + 0.03 * ring, 0.042 + 0.032 * ring, 40]} />{mat(Math.max(0, 0.65 - ring * 0.1), '#f3f1df')}</mesh> : null}
    </group>
  );
};
const Room: React.FC<{r: Built; clock: number; D: number; top: number; parts: Part[]; mats: Mats; own: Own; light?: {value: number}}> = ({r, clock, D, top, parts, mats, own, light}) => (
  <group position={[r.pose.x, 0, r.pose.z]} rotation={[0, -r.pose.h, 0]}>
    {[false, true].map((drop) => {
      const e = r.def?.exit.drop;
      if (drop && e && clock >= e.at) return <Panels key="panels" r={r} clock={clock} parts={parts} mats={mats} own={own} light={light} />;
      return drop && !e ? null : (
        <group key={String(drop)}>
          {parts.filter((t) => !!t.drop === drop).map((t, i) => {
            const [o, sc] = press(t.showAt, clock), k = o < 1 ? o * sc : 1, v = t.pivot;
            if (t.swing && t.nail) { const [a, g, n] = [sway(t.swing, clock), t.geo, t.nail]; return <mesh key={i} geometry={g} material={typeof t.mat === 'string' ? mats[t.mat] : t.mat} frustumCulled={false} rotation={[0, 0, a]} position={[n[0] - n[0] * Math.cos(a) + n[1] * Math.sin(a), n[1] - n[0] * Math.sin(a) - n[1] * Math.cos(a), 0]} />; }
            return o > 0 ? <mesh key={i} geometry={t.geo} material={typeof t.mat === 'string' ? mats[t.mat] : t.mat} renderOrder={t.order || 0} frustumCulled={false} scale={k} position={v ? [v[0] * (1 - k), 0, v[2] * (1 - k)] : [0, 0, 0]} /> : null;
          })}
          {own.wallLines.filter((l) => !!l.drop === drop).map((l, i) => { const [o, sc] = press(l.at, clock, l.hide, l.fade); return o > 0 ? <mesh key={`l${i}`} geometry={l.geo} scale={sc} position={[l.c[0] * (1 - sc), l.c[1] * (1 - sc), l.c[2] * (1 - sc)]} renderOrder={l.order ?? 2} frustumCulled={false}><meshBasicMaterial {...grade(l.keep ?? 0.35, light)} map={l.tex} vertexColors transparent depthWrite={false} side={THREE.DoubleSide} opacity={o} /></mesh> : null; })}
        </group>
      );
    })}
    {(r.def?.decor || []).map((d, i) => (d.kind === 'drip' ? <Drip key={`d${i}`} d={d} top={top} clock={clock} /> : null))}
    {r.def?.exit.door ? <Door r={r} clock={clock} front={own.door!} back={own.doorBack!} edge={own.doorEdge!} word={own.doorWord} /> : null}
    {own.signs.map((s, i) => {
      const y = (s.w.y ?? 2.2) + s.h / 2, sway = 0.022 * Math.sin((clock / D) * Math.PI * 2 * 5);
      return (
        <group key={i} position={[0, top, -(s.w.at ?? 2)]} rotation={[sway, 0, 0]}>
          <mesh position={[0, y - top - s.h / 2, 0]} material={[own.board!, own.board!, own.board!, own.board!, s.mat, own.board!]}><boxGeometry args={[s.bw, s.h, 0.045]} /></mesh>
          {[-1, 1].map((g) => <mesh key={g} position={[g * s.bw * 0.38, (y - top) / 2, 0]} material={mats.dark}><boxGeometry args={[CORD, top - y, CORD]} /></mesh>)}
        </group>
      );
    })}
  </group>
);
type Own = {wallLines: {at?: number; hide?: number; fade?: number; drop?: boolean; order?: number; keep?: number; c: V3; geo: THREE.BufferGeometry; tex: THREE.Texture}[]; doorWord?: {w: Word; lines: THREE.Texture[]}; door?: THREE.Material; doorBack?: THREE.Material; doorEdge?: THREE.Material; board?: THREE.Material; signs: {w: Word; bw: number; h: number; mat: THREE.Material}[]};

const View: React.FC<{cam: Cam; p: RoomWalkProps; mood: number}> = ({cam, p, mood}) => {
  const scene = useThree((s) => s.scene);
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  useLayoutEffect(() => {
    const [cx, cy] = p.camera?.centre ?? [468, 894];
    camera.fov = p.camera?.fov ?? 70; camera.near = 0.06; camera.far = 60; camera.aspect = W / H;
    camera.setViewOffset(W, H, W / 2 - cx, H / 2 - cy, W, H);
    camera.rotation.order = 'YXZ'; camera.rotation.set(cam.pitch, -cam.h, 0); camera.position.set(cam.x, cam.y, cam.z);
    camera.updateProjectionMatrix(); camera.updateMatrixWorld();
    const m = p.mood, [n, f] = m?.fog ?? [6, 26];
    if (!scene.fog) scene.fog = new THREE.Fog(m?.fogColor ?? '#4a3d17', 1, 100);
    (scene.fog as THREE.Fog).near = m ? n + (60 - n) * mood : 900; (scene.fog as THREE.Fog).far = m ? f + (200 - f) * mood : 1000;
    G.mood.value = mood; G.gain.value = m?.gain ?? 0.55; G.sat.value = m?.sat ?? 0.72;
  });
  return null;
};


const useWorld = (p: RoomWalkProps, L: Layout, imgs: Record<string, HTMLImageElement> | null) => useMemo(() => {
  if (!imgs) return null;
  const c = {...COLORS, ...(p.colors || {})} as Colors, seed = p.seed ?? 1, tex = {paper: wallpaper(c, seed), carpet: carpetTex(c, seed), ceiling: ceilingTex(c, seed), lamp: lampTex(), card: cardTex(c, seed), shade: shadeTex()};
  const matsFor = (l?: {value: number}): Mats => ({
    paper: basic({map: tex.paper, vertexColors: true}, 0, l), carpet: basic({map: tex.carpet, vertexColors: true}, 0, l), ceiling: basic({map: tex.ceiling, vertexColors: true}, 0, l),
    trim: basic({vertexColors: true}, 0, l), lamp: basic({map: tex.lamp, vertexColors: true}, 0.8, l), card: basic({map: tex.card, vertexColors: true}, 0, l),
    shade: basic({map: tex.shade, transparent: true, depthWrite: false}), tape: basic({vertexColors: true}), dark: basic({color: '#5b4027'}),
  });
  const shared = matsFor();
  
  const rooms = [...L.main, ...L.extra].map((r) => {
    const top = r.top, light = r.def?.flicker ? {value: 1} : undefined, mats = light ? matsFor(light) : shared, print = (t: THREE.Texture) => basic({map: t, vertexColors: true, transparent: true, depthWrite: false}, 0.35, light);
    const falls = (s: Side) => s === 'front' && !!r.def?.exit.drop;
    const parts = buildRoom(r, top, c), own: Own = {signs: [], wallLines: []}, def = r.def;
    (def?.words || []).forEach((w, i) => {
      const s2 = seed + r.index * 31 + i, pw = w.width * (1 + PAD * 2), ph = w.height + w.width * PAD * 2;
      if (w.on === 'wall' && (w.showAt || w.hideAt !== undefined || falls(w.side || 'front'))) {
        const s = w.side || 'front', [u, f] = wallPoint(r, s, wallA(r, s, w.at ?? 0));
        w.lines.forEach((_, q) => own.wallLines.push({at: w.showAt?.[q], hide: w.hideAt, drop: falls(s), c: [u, w.y ?? 1.5, -f], geo: flat(r, top, 'wall', s, w.at ?? 0, w.y ?? 1.5, pw, ph, w.off ?? 0.004), tex: wordTex(w, c, s2, q)}));
      } else if (w.on === 'wall') parts.push({geo: flat(r, top, 'wall', w.side || 'front', w.at ?? 0, w.y ?? 1.5, pw, ph, 0.004), mat: print(wordTex(w, c, s2)), order: 2});
      if (w.on === 'carpet' || w.on === 'ceiling') parts.push({geo: flat(r, top, w.on, 'front', w.at ?? r.length / 2, 0, pw, ph, w.on === 'carpet' ? 0.005 : 0.012), mat: print(wordTex(w, c, s2)), order: 2});
      if (w.on === 'ceiling') parts.push({geo: flat(r, top, 'ceiling', 'front', w.at ?? r.length / 2, 0, pw + 0.12, ph + 0.12, 0.009), mat: basic({color: '#fffaea'}), order: 1});
      if (w.on === 'sign') { const bw = w.width * 1.14, h = w.height * 1.42; own.signs.push({w, bw, h, mat: basic({map: signTex(w, c, bw, h)})}); own.board = basic({color: '#b98a55'}); }
    });
    (def?.pictures || []).forEach((q) => {
      if (q.draw || q.showAt !== undefined || q.hideAt !== undefined) {
        const pt = wallPoint(r, q.side, wallA(r, q.side, q.at));
        own.wallLines.push({at: q.showAt, hide: q.hideAt, fade: q.fade ?? 6, drop: falls(q.side), order: q.draw === 'stain' ? 0.5 : q.draw === 'loading' ? 2 + Math.max(0, q.showAt ?? 0) * 1e-4 : 3, keep: q.draw === 'stain' ? 0 : 0.75, c: [pt[0], q.y ?? 1.5, -pt[1]], geo: flat(r, top, 'wall', q.side, q.at, q.y ?? 1.5, q.width, q.height, q.off ?? (q.draw === 'stain' ? 0.002 : 0.02)), tex: pictureTex(q, q.src ? imgs[q.src] : undefined)});
        return;
      }
      const drop = falls(q.side), mat = basic({map: pictureTex(q, q.src ? imgs[q.src] : undefined), vertexColors: true}, q.keep ?? 0.75, light);
      if (q.on === 'doorway') { parts.push({geo: flat(r, top, 'wall', q.side, q.at, q.height / 2, q.width, q.height, -0.115), mat}); return; }
      const y = q.y ?? 1.55, b = 0.055, shell = new Mesh(new THREE.Color(q.frame || '#6b3f22')), lit = lightOf(r, top), a = wallA(r, q.side, q.at), n = wallDirs(q.side).normal;
      const bar = (a0: number, a1: number, y0: number, y1: number) => { const v = wallPoint(r, q.side, a0, 0), e = wallPoint(r, q.side, a1, -0.05); shell.box([Math.min(v[0], e[0]), y0, Math.min(v[1], e[1])], [Math.max(v[0], e[0]), y1, Math.max(v[1], e[1])], (z, m) => lit(z, Math.abs(m[1]) > 0.5 ? m : [n[0], 0, n[1]])); };
      const w2 = q.width / 2, h2 = q.height / 2, sw = q.swing && q.side === 'front' ? {swing: q.swing, nail: [a - r.left, y + h2 + b] as V2} : {};
      bar(a - w2 - b, a - w2, y - h2 - b, y + h2 + b); bar(a + w2, a + w2 + b, y - h2 - b, y + h2 + b); bar(a - w2, a + w2, y + h2, y + h2 + b); bar(a - w2, a + w2, y - h2 - b, y - h2);
      parts.push({geo: flat(r, top, 'wall', q.side, q.at, y - 0.05, q.width + 0.5, q.height + 0.55, 0.003), mat: basic({map: mats.shade && (mats.shade as THREE.MeshBasicMaterial).map, transparent: true, depthWrite: false}), order: 1, drop});
      parts.push({geo: shell.build(), mat: 'trim', drop, ...sw}, {geo: flat(r, top, 'wall', q.side, q.at, y, q.width, q.height, 0.03), mat, drop, ...sw});
    });
    const d = def?.exit.door;
    if (d) {
      const w = def!.words?.find((q) => q.on === 'door');
      own.door = basic({map: doorTex(d, def!.exit.width, def!.exit.height, c)}); own.doorBack = basic({map: doorTex(d, def!.exit.width, def!.exit.height, c), color: '#dcdcdc'}); own.doorEdge = basic({color: '#e2b866'});
      if (w) own.doorWord = {w, lines: w.lines.map((_, i) => doorLineTex(w, i, c))};
    }
    return {r, parts, own, mats, light};
  });
  return {mats: shared, rooms, track: p.track ? buildTrack(p, L, c) : [], strips: (p.tracks || []).map((t) => buildStrip(t, L, c))};
}, [p, L, imgs]);

export const RoomWalk: React.FC<RoomWalkProps> = (p) => {
  const frame = useCurrentFrame();
  const {delayRender, continueRender, cancelRender} = useDelayRender();
  const [imgs, setImgs] = useState<Record<string, HTMLImageElement> | null>(null);
  const [hold] = useState(() => delayRender('RoomWalk: lettering and pictures'));
  const key = JSON.stringify(p), props = useMemo(() => p, [key]);
  const L = useMemo(() => layout(props), [props]);
  useEffect(() => {
    const srcs = [...new Set(props.rooms.flatMap((r) => (r.pictures || []).map((q) => q.src).filter(Boolean) as string[]))];
    const load = (s: string) => new Promise<[string, HTMLImageElement]>((ok, no) => { const i = new Image(); i.onload = () => ok([s, i]); i.onerror = () => no(new Error(`RoomWalk: picture not found: public/${s}`)); i.src = staticFile(s); });
    const face = new FontFace(FACE, 'local("Futura-CondensedExtraBold"), local("Futura Condensed ExtraBold")');
    Promise.all([face.load().then((f) => { (document.fonts as any).add(f); }), Promise.all(srcs.map(load))]).then(([, list]) => setImgs(Object.fromEntries(list))).catch((e) => cancelRender(e));
  }, [props, cancelRender]);
  const world = useWorld(props, L, imgs);
  useEffect(() => { if (world) continueRender(hold); }, [world, hold, continueRender]);
  const cam = cameraAt(props, L, frame), mood = moodAt(props, frame);
  world?.rooms.forEach((q) => { if (q.light) q.light.value = flickerAt(q.r.def, L.D, frame); });
  const base = Math.floor(distAt(L, frame) / L.total);
  return (
    <AbsoluteFill style={{backgroundColor: '#e9c55a'}}>
      {world ? (
        <ThreeCanvas width={W} height={H} dpr={props.supersample ?? 1.5} flat gl={{antialias: true, preserveDrawingBuffer: true}} camera={{fov: 70, near: 0.06, far: 60}}>
          <color attach="background" args={['#e9c55a']} />
          <View cam={cam} p={props} mood={mood} />
          {[-1, 0, 1].map((k) => {
            const q: Pose = L.powers[base + k];
            return q ? (
              <group key={base + k} position={[q.x, 0, q.z]} rotation={[0, -q.h, 0]}>
                {world.rooms.map(({r, parts, own, mats, light}, i) => <Room key={i} r={r} D={L.D} clock={frame - (base + k) * L.D} top={r.top} parts={parts} mats={mats} own={own} light={light} />)}
                {world.strips.map((t, i) => <Track key={`s${i}`} t={t} copy={k + 1} clock={frame - (base + k) * L.D} mats={world.mats} />)}
                {world.track.map((t, i) => <mesh key={`t${i}`} geometry={t.geo} material={world.mats.tape} renderOrder={1} frustumCulled={false} />)}
              </group>
            ) : null;
          })}
        </ThreeCanvas>
      ) : null}
      {props.debug ? <div style={{position: 'absolute', left: SAFE.x0, top: SAFE.y0, width: SAFE.x1 - SAFE.x0, height: SAFE.y1 - SAFE.y0, outline: '4px dashed #06f'}} /> : null}
    </AbsoluteFill>
  );
};

const demo: RoomWalkProps = {
  durationInFrames: 120,
  rooms: [{id: 'demo', left: 1.5, right: 1.5, length: 5, exit: {side: 'front', width: 2, height: 2.35}, keys: [[0, 0.5]]}],
};
export const RoomWalkComposition = (
  <Composition id="RoomWalk" component={RoomWalk as any} durationInFrames={120} fps={30} width={W} height={H} defaultProps={demo as any}
    calculateMetadata={({props}: any) => { checkRoomWalk(props); return {durationInFrames: props.durationInFrames}; }} />
);
