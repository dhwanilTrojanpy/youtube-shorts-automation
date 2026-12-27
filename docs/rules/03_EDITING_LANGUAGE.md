# THE FOLD: editing and animation language for story Shorts

26 December 2026. Vertical 1080x1920, 30 fps, 25 to 50 s.

**How to read this.** [S] = from a source, linked. [T] = I built and rendered it today in a small test. [P] = read in our own project files. Everything unmarked is my judgement. No source I found measures whether any editing style raises Shorts retention, so nothing here is promised to.

**Two things to settle first**
- The project still says no Shorts: `"shorts_enabled": false` in `config/channel.json` and the channel files, and `CLAUDE.md`. If the new line is confirmed, those need changing. I changed nothing.
- The design rulebook allows a signature transition only at chapter, date and title cards (10.2), an effect at most twice per video (scene rule 7), and entrances of 24 frames at most (9.3.1). THE FOLD needs a written exception for Shorts: here the fold is the structure, not an effect.

## 1. The signature

**The whole Short lives on one paper object. It opens fold by fold. Each fold uncovers the next real photo or a playing clip inside the panel. The last fold uncovers the answer. Then the object folds shut to the exact first frame.**

What makes it ours rather than a paper transition:
1. **One object, never replaced.** A transition swaps picture A for B. Here A stays attached to B, and the viewer sees how much paper is still folded.
2. **The unopened part is the suspense.** A thick folded edge stays in view until the answer.
3. **The object belongs to the story**: road strip, freight form, memo, scorecard, parcel. If the object would suit another story, choose again.
4. **Real footage plays on the paper**, bending in perspective while it opens.
5. **The loop is physical.** Closing the object is the ending.

**Honest limits.** Paper-unfold transitions are sold as ready-made packs ([Motion Array](https://motionarray.com/after-effects-templates/unfolding-paper-transitions-42365), [collection on CodeCanyon](https://codecanyon.net/collections/11695209-longform-paper)) [S], and our own `Longform.tsx` already has a two-leaf `longform` transition [P]. The fold itself is not new. The claim to originality rests on points 1 to 5, so if a build uses folds merely as cuts, it is a template again.

**Shared by all Shorts:** the hinge engine, the fold every 4 to 7 s, the physical loop, the safe box, the small BU mark. **Never shared:** object, fold direction, camera path, palette, type, caption treatment, sound, ending.

**Opening half-second**
- Frame 0: a real clip is already moving on panel 1. No logo, title card or fade.
- Frames 0 to 15: the folded edge gives one small tug (2 to 4 degrees), so the picture is seen to be an object.
- The first line is already printed on the picture at frame 0.
- If no moving clip exists, use a photo with a real depth move (device 1), not a plain zoom.

**Ending**
- The last sentence stops in the middle, and the first sentence completes it.
- The object refolds in 40 to 48 frames, inner panels first, 3 frames apart.
- The last frame must match frame 0 in paper position, light, text and clip frame. Start the opening clip at source frame 45. During the refold, show source frames 0 to 44 on panel 1. It then runs forward into frame 45 at the loop. `<OffthreadVideo>` cannot play backwards ([Remotion](https://www.remotion.dev/docs/offthreadvideo)) [S].
- No like, share or subscribe tags on the paper. They break the loop.

## 2. The fold engine

### 2.2 Structure
```
AbsoluteFill            real photo of the place, blurred and dark (never a flat colour)
  AbsoluteFill          perspective: 2400px; perspectiveOrigin: 50% 40%
    div (the object)    preserve-3d; camera = its translate + slight rotateX 5 to 7 deg
      Panel 1           preserve-3d
        slabs           6 to 9 paper-coloured copies, 1 px apart in Z = thickness
        front face      picture or clip + fibre + shading (this one may clip its contents)
        back face       only for doors and wrapping, rotated 180 deg
        Panel 2         nested INSIDE panel 1, hinged on its edge, and so on
```
Nesting is what makes it one object: when panel 2 moves, panel 3 goes with it.

Sizes that worked: panel 1040 px wide, 1500 px tall. At 1240 px tall, too much dead background showed below.

### 2.3 Hinge timing (one fold = 30 frames)
| Frames | Angle | What happens |
|---|---|---|
| 0 to 2 | 140 to 128 | tug; paper sound starts |
| 2 to 19 | 128 to -4 | swing, bezier (0.35, 0, 0.2, 1) |
| 19 to 25 | -4 to 1.2 | overshoots flat, comes back; soft slap at 19 |
| 25 to 30 | 1.2 to 0 | settles |

- The camera starts 4 frames after the hinge and arrives with it, bezier (0.3, 0, 0.15, 1), so the hand leads and the eye follows.
- Vary each fold a little: 26 to 34 frames, overshoot 2 to 5 degrees, up to 0.8 degree of roll. Use `random('seed')`, never `Math.random`.
- Between folds, something always moves: the clip, a slow drift of about 0.5 px a frame, or ink being drawn.
- The last fold is slower (36 to 40 frames) after a half-second pause.

### 2.4 Light, crease, shadow, thickness
| Part | How | Values |
|---|---|---|
| Shading | dark overlay driven by `sin(angle)`, stronger near the hinge | up to 0.8 at 90 degrees, 0 when flat |
| Crease | bright line, then dark falloff, on the child's hinge edge | 2 px cream at 55%; 90 px fade from black 50%; stays faintly after settling |
| Cast shadow | gradient on the neighbour, beside the hinge | 90 px at 22% at rest; to 290 px at 62% mid-swing |
| Thickness | stacked slabs in two alternating paper tones | 6 to 9 px in total |
| Paper | static noise (`feTurbulence`) at about 20%, over a 22 px bare margin | render once to PNG if slow |
| Wear | a few pale scuffs along each crease, drawn once | visible only close up |

The test's shading was a little too gentle on bright photos. Start at 0.8 and judge by eye. Keep all shading off a face once the panel is flat.

### 2.5 Tested code (strip)
```tsx
const CL = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
const PW = 1040, PH = 1500, T = 9;
/** hinge angle in degrees: 140 = tucked behind, 0 = flat. 2 f tug, 17 f swing, one 4-degree overshoot, settle */
export const hinge = (f: number, at: number) => {
  const t = f - at;
  if (t <= 0) return 140;
  if (t <= 2) return interpolate(t, [0, 2], [140, 128], CL);
  if (t <= 19) return interpolate(t, [2, 19], [128, -4], {...CL, easing: Easing.bezier(0.35, 0, 0.2, 1)});
  if (t <= 25) return interpolate(t, [19, 25], [-4, 1.2], {...CL, easing: Easing.inOut(Easing.quad)});
  return interpolate(t, [25, 30], [1.2, 0], CL);
};
const Panel: React.FC<{i: number; items: string[]; ats: number[]}> = ({i, items, ats}) => {
  const f = useCurrentFrame();
  if (i >= items.length || (i > 0 && f <= ats[i - 1])) return null;
  const a = i === 0 ? 0 : hinge(f, ats[i - 1]);
  const next = i + 1 < items.length ? hinge(f, ats[i]) : 0;
  const s = Math.sin((Math.max(0, Math.min(180, a)) * Math.PI) / 180);
  const lit = a > 90 ? 0.75 : 0.8 * s;
  const contact = i + 1 >= items.length ? 0 : next > 90 ? (140 - next) / 50 : Math.sin((Math.max(0, next) * Math.PI) / 180); // 0 while waiting
  return (
    <div style={{position: 'absolute', left: 0, top: i === 0 ? 0 : PH - 0.5, width: PW, height: PH, transformOrigin: '50% 0%', transformStyle: 'preserve-3d', transform: `rotateX(${-a}deg)`}}>
      {Array.from({length: T}, (_, k) => <div key={k} style={{position: 'absolute', inset: 0, background: k % 2 ? '#cbbfa3' : '#b5a88b', transform: `translateZ(${-k - 1}px)`}} />)}
      <div style={{position: 'absolute', inset: 0, transform: 'translateZ(0px)', backfaceVisibility: 'hidden'}}>
        <Face src={items[i]} label={`panel ${i + 1}`} />
        <div style={{position: 'absolute', inset: 0, background: `linear-gradient(180deg, rgba(10,8,4,${lit}), rgba(10,8,4,${lit * 0.45}))`}} />
        {i > 0 ? <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 90, background: `linear-gradient(180deg, rgba(255,250,235,${0.55 - 0.25 * s}) 0 2px, rgba(0,0,0,0.5) 4px, rgba(0,0,0,0) 90px)`}} /> : null}
        {i + 1 < items.length ? <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 90 + 200 * contact, background: `linear-gradient(0deg, rgba(0,0,0,${0.22 + 0.4 * contact}), rgba(0,0,0,0))`}} /> : null}
      </div>
      <Panel i={i + 1} items={items} ats={ats} />
    </div>);
};
```
`Face` holds the picture: an `overflow: hidden` box with `<OffthreadVideo muted>` or `<Img>` at `object-fit: cover`, the fibre layer and the printed text. Camera: `top: 40 - cam`, where `cam` adds one panel height per fold.

**Doors (story 2):** two half-width panels hinged at the outer edges, `rotateY(-a)` on the left and `rotateY(a)` on the right, 0 to 172 and back to 168 degrees, the right door 4 frames later. Both doors show the same clip, each offset to its own half, so the closed crate reads as one picture. Lift the doors a few px in Z above the inside panel.

### 2.6 Pitfalls
| Pitfall | Fix | Basis |
|---|---|---|
| Positive `rotateX` with a top hinge swings the panel toward the camera, so blank paper covers the picture | use `rotateX(-angle)` to tuck behind | [T], went wrong first |
| Waiting panels show through or cover others | do not mount a panel until its fold starts | [T] |
| The first half of a behind-swing is invisible | start at 140 degrees, not 180 | [T] |
| `overflow: hidden`, `opacity` under 1, `filter`, `clip-path`, `mask`, `mix-blend-mode` on a preserve-3d element flatten it | put them only on the flat faces, never on a panel or the object | [MDN](https://developer.mozilla.org/en-US/docs/Web/CSS/transform-style) [S] |
| Mirrored picture seen from behind | `backfaceVisibility: hidden` plus a separate back face | [MDN](https://developer.mozilla.org/en-US/docs/Web/CSS/backface-visibility) [S] |
| Hairline gap at the hinge | overlap by 0.5 px | [T], none seen |
| Flat surfaces at the same depth flicker | keep 1 px or more of Z between them | general knowledge |
| CSS transitions or unseeded randomness flicker | drive everything from `useCurrentFrame()` | [Remotion](https://www.remotion.dev/docs/flickering) [S] |
| Photos as CSS `background-image` may be captured before loading | use `<Img>` | same page [S] |
| Slow headless render | keep the GPU renderer on; the project already sets `angle` | [Remotion](https://www.remotion.dev/docs/gpu) [S], [P] |
| Clip restarts when its panel mounts | wrap in `<Sequence from>` and set `trimBefore` | [Remotion](https://www.remotion.dev/docs/offthreadvideo) [S] for the prop |
| Heavy frames | at most 2 clips playing at once; hold finished panels as stills | judgement |

`<OffthreadVideo>` renders each frame as an image [S], which is why it maps to a panel like a photo. Remotion now recommends `<Video>` from `@remotion/media` for speed ([comparison](https://www.remotion.dev/docs/video-tags)) [S]. The package is installed but not in our `package.json`. Stay with `<OffthreadVideo>`, which the project uses and I tested.

## 3. Safe area
| Edge | Keep clear | What sits there |
|---|---|---|
| Top | 288 px | app header area |
| Right | 192 px | like, comment, share buttons |
| Bottom | 672 px | channel, title, sound |
| Left | 48 px | edge margin |

**Everything to be read, and every face's eyes, stays in x 48 to 888, y 288 to 1248 (840x960).**
- Source: [Google's vertical overlay](https://services.google.com/fh/files/misc/youtubesafezoneoverlay_vertical_final.png), measured in our earlier work [P]; [Strike Social](https://strikesocial.com/?p=264470) gives the same four numbers [S].
- Caution: this is an advertising guide. [Reap](https://reap.video/blog/short-form-video-safe-zones) notes that YouTube gives no official figure for ordinary Shorts [S]. Check one private upload on a phone.
- Paper and pictures fill the full frame. The bottom 672 px is where the next fold swings in: movement there is seen, and nothing there needs reading.

## 4. Text, captions and sources
- Text is **printed on the panel**, so it folds with the paper. It never floats.
- A line appears as a whole phrase of 2 to 6 words, inked in over 4 to 6 frames, and **stays**. Two or three lines build up per panel. No bouncing, no word-by-word highlight.
- Why phrases: viewers in one eye-tracking study understood less as subtitles got faster, across 12, 20 and 28 characters a second ([Cambridge](https://www.cambridge.org/core/journals/applied-psycholinguistics/article/abs/why-subtitle-speed-matters-evidence-from-word-skipping-and-rereading/A7DB0CBF5910353143738CF9C1721317)) [S]. Aim for 15 or under. I found no study of bouncing word captions, so that ban is taste and the owner's direction.
- Place text on a quiet part of the real picture (sky, road, wall, shadow). If there is none, darken that part of the photo as if in the fold's shade.
- No new text while a panel swings. Text rests where the camera stops, y 900 to 1190.
- Sizes: printed line 56 to 68 px, one key word or number 120 to 200 px, source 30 px. Contrast 4.5:1 or more under 48 px.
- Source and date: typed on the panel's bare paper edge or beside the picture, inside the safe box, for 45 frames or more. News clips add "News excerpt", outlet and date, with the broadcaster's logo untouched.
- Upload a full .srt as well.

**Prop honesty.** Objects we make carry no emblem, seal, letterhead, signature, serial number or invented quote, and a small "Illustration" tag. A real document appears as a photo or scan *on* a panel, with its source. The two never blend.

## 6. Six devices for inside a panel
Use two or three per Short, at most once each. Effort: S small, M medium, L large.

| Device | Build | Needs | Risk |
|---|---|---|---|
| 1. **Stand-up photo** | Cut the subject with our own mask (`rembg` is installed). Subject 40 to 80 px forward in Z, background 1.04 scale; it rises 6 to 10 degrees as the panel lands | sharp photo, clear edge, licence allowing changes | M. Bad hair edges and holes behind the subject look cheap. Never warp a face |
| 2. **Map lands in a photo** | Route draws in 18 to 24 frames; the map tile under the pin opens as a small flap onto the real place | our map; photo of that exact place | M. A stand-in photo must be labelled |
| 3. **The line lifts off** | Highlight a sentence on the real scan, raise that strip 60 px in Z over 14 frames; it becomes the printed line | readable scan, exact words | M. Retyping it loses the proof |
| 4. **Crowd to one** | A panel with a real crowd and its true number folds in half, then half again, down to a small square reading "1" | crowd photo, two sourced numbers | M. Never retouch people out |
| 5. **Shape match across the crease** | Last shape on panel A meets the first on B at the hinge: road to ink line, crease to horizon | two real pictures planned together | S, but slow to find |
| 6. **Freeze and pen** | Clip holds; a pen loop draws in 12 frames; 2 to 5 words; the clip resumes | licensed or short news clip | S. Never circle a face as if accused; keep the freeze obvious |

## 8. Sound rules

> **Later rule, and it wins (docs/RULEBOOK.md step 9):** the finished Short carries voice and music only. No sound effect plays when a photo, page or fold changes; the changes land on the beat of the music. Rules 1, 2 and 4 below describe the first tests and are kept for anyone who wants paper sounds on their own channel.
1. Voice first. Every fold has a sound, and no sound appears without a cause on screen.
2. Build each fold from three layers: drag (frame 2), air (8), soft slap (19). Use at least 4 takes and vary pitch slightly. `assets/sfx` holds only one `paper.wav` [P], so we need more.
3. No whoosh, riser, boom or bell on folds. They turn paper into a template.
4. One place-sound per panel. It changes when the paper opens, as if the panel were a window.
5. One music idea per Short, under the voice, with one planned drop before the last fold.
6. Subtract for the answer. The sound designer of The Last Dance describes the work as often "subtracting things" and used foley selectively ([A Sound Effect](https://www.asoundeffect.com/the-last-dance-michael-jordan-sound/)) [S].
7. Starting mix, to judge by ear: music 18 to 22 dB under the voice, paper 10 to 14 dB under, place-sound 20 dB under.
8. Do not pass off added sound as the clip's own. The clip's own sound plays clean.
9. It must work muted: check that the printed lines alone tell the story.
10. The last half-second and first half-second share one sound, so the loop has no click.

## 9. What to avoid
| Avoid | Why |
|---|---|
| **The generic "Vox kit"**: yellow highlighter, torn cut-outs, 12 fps jitter, halftone, one loud accent | An AI-tool guide from July 2026 lists almost exactly this recipe and says clips can be generated in about a minute ([Easy-Peasy](https://easy-peasy.ai/blog/how-to-make-vox-style-videos-with-ai)) [S]. It no longer signals craft |
| **Bouncing word-by-word captions**, stock gradient behind | Hides the picture, reads as an automatic tool, and the owner has ruled it out |
| **Folds used as cuts**: same speed, direction and sound each time | It becomes the preset packs in section 1 |
| Slow zoom on every still | One speed for everything is what the disliked sample did [P] |
| Zoom punches, shakes, flashes, glitch | Noise in a quiet story; no evidence found that they help |
| A fold across a face, news banner or line being read | Damages the evidence |
| Fake aged documents | Misleads; see prop honesty |
| Rolling counters | Show false numbers on the way |

## 10. What current practice says
- **Handmade is the 2026 direction.** Creative Bloq presents visible craft as a reaction to slick AI imagery ([article](https://www.creativebloq.com/design/graphic-design/texture-warmth-and-tactile-rebellion-the-big-graphic-design-trends-for-2026)) [S]. Storyblocks calls collage a rising trend ([article](https://www.storyblocks.com/resources/blog/collage-and-mixed-media-animation-in-video)) [S]. So paper alone will not stand out; the object must mean something.
- **Vox** made real construction-paper visuals for one film, turned a paper clock into a pie chart, and its art director warns that too much polish can feel like an advert ([Storybench, 2024](https://www.storybench.org/?p=21229)) [S].
- **The low-frame-rate look** (12 fps graphics in a 24 fps film) is a known Vox-style trick ([PremiumBeat](https://www.premiumbeat.com/blog/replicating-vox-motion-graphic/)) [S]. We skip it: smooth folds look more physical and less borrowed.
- **"Change something every 2 to 3 seconds"** is common advice from tool sellers, given without evidence in what I found. Our folds come every 4 to 7 s with smaller changes between.
- **Newsrooms** are moving explainers to vertical, but one Nieman Lab prediction doubts that views alone bring followers or trust ([Nieman Lab](https://www.niemanlab.org/2025/12/newsroom-vertical-video-meets-a-crossroads/)) [S].

**Not found or not done.** No usable primary source on how Johnny Harris, Bloomberg, NYT, WSJ, Netflix promos or Indian explainers cut vertical video in 2026. I watched no videos and opened no YouTube pages. Speed ramps and match cuts turned up only general advice. Facts marked "search summary" were not read in the original article.
