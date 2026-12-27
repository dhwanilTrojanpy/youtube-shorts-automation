# Fold engine (`FoldStrip`)

One strip of paper opens downward fold by fold, real photos and clips play on its panels, then it folds shut to frame 0 and loops.
1080 x 1920, 30 fps. Look and timing come from `docs/rules/03_EDITING_LANGUAGE.md`.

| File | What it is |
|---|---|
| `src/FoldStrip.tsx` | the engine; **the full props list is the comment block at the top** |
| `examples/fold-demo/props.json` | working example with every feature (placeholder pictures, never publish) |
| `public/fold/paper_fibre.png` | static paper texture, made by `make_paper_fibre.py` next to it |
| `public/jobs/demo/` | placeholder media for the example |

## Render
From `remotion/`, one render at a time:

```
npx remotion render src/index.ts FoldStrip <out.mp4> --props=<props.json> --crf=15 --concurrency=3 --log=error
```
`remotion.config.ts` already sets the `angle` renderer.

**If it stops with "Waiting for root component to load":** on 26 December 2026 every composition failed this way, old ones too.
Chrome's separate GPU process delivered no animation frames. The cause was not found. What worked was a two-line script that starts
the same browser with one more flag, passed as `--browser-executable=<script>` (make it executable):

```
#!/bin/sh
exec "<remotion>/node_modules/.remotion/chrome-headless-shell/<version>/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell" "$@" --in-process-gpu
```

## Filling in a story
1. Put media in `public/jobs/<slug>/` and give paths relative to `public/`.
2. Set `foldAt` for each panel from the recorded voice. A fold takes 26 to 34 frames, the last one 36 to 40.
3. Positions are panel pixels (1040 x 1500). Screen x = panel x + 20, screen y = panel y + 24, give or take a few px for the tilt.
   Keep words inside about x 34 to 862, y 275 to 1215. Render one still with `"debug": true` to see the safe box.
4. Thread: draw one path in strip pixels (panel i starts at y = i x 1500), always running downward, and give `keys` as frame and y.
   Bring the tip to the crease just as the next panel lands.
5. Refold: `refold.at + refold.frames` must equal `durationInFrames`. An opening clip needs `trimBefore` of at least `refold.frames`
   (times `playbackRate`). The render stops with a clear message if either is wrong, or if two folds overlap.
6. Place paper sounds by hand in `audio.sfx`: `foldAt + 2` for the drag, about `foldAt + 19` for the slap.

## How the loop works
During the refold, panel 0 runs on its own clock, which counts up to 0. Its clip plays the source frames just before `trimBefore`,
so the last frame is one ordinary step before frame 0, not a copy of it (a copy would stutter). The thread runs back to its frame 0
position, and the drift makes whole turns over the Short.
Panel 0 text with `at` above 0 is absent when the panel returns, as at frame 0.

## Known limits
- **Two clips at most are mounted.** A third gets its `still` picture, or an empty dark box if it has none. Use one clip per panel.
  While a clip's panel is refolding it is held on its last frame, or on `still`, which is quicker.
- A clip that is shorter than the time its panel is open is not detected. Check lengths, and remember the lead-in on panel 0.
- Panels are stiff. The bend of the paper is painted light, not real curvature.
- `camera.keys` replace the fold-following camera completely. A scale above 1 moves text out of the safe box.
- `counters` roll through false numbers. Prefer a printed line for a sourced figure.
- The thread lies on top of pictures and open flaps. Route it round faces and words.
- The bottom 300 px or so show only the blurred background. Choose a background with some light in it.
- Tested on a 20 s, 5-panel piece. Not tested: more than 5 panels, 4K (`--scale=2`), voice or music, a phone.

## Reusing the parts for the other folds (the crate and the torch letter are built, see below)
Exported and independent of the strip: `hinge`, `refoldAngle`, `foldLook`, `Slabs`, `PanelBack`, `FaceShade`, `CreaseWear`,
`CastShadow`, `FoldedStack`, `Fibre`, `PanelFace`, `Media`, `PrintedLine`, `PaperWindow`, `SafeGuide`. Sizes are fixed at `PW` x `PH` in
`PanelFace` and `FoldedStack`; make those two props first when a panel has another shape.

| Variant | Reuse | New work |
|---|---|---|
| Doors or crate | `Slabs`, `PanelBack`, `FaceShade`, `CreaseWear`; the `doors` mode of `PaperWindow` is a small version | hinge on the outer edges with `rotateY`, angle 0 to 172 and back to 168; one clip shared by both doors, each showing its half; camera pushes in |
| Page with torchlight | `hinge` for the top and bottom thirds, `PanelFace` | a dark layer with a radial-gradient hole on the flat face, moved by slow noise and resting on each phrase |
| Programme or ledger | `PanelFace`, `CreaseWear`, `CastShadow` turned by 90 degrees | hinge on a centre spine (`rotateY`), a flap that lifts, handwriting drawn with `paths` |
| Wrapped parcel | `Slabs`, `PanelBack`, `FaceShade` | triangular corners: cut the shape with `clip-path` on the flat faces only, hinge on the diagonal with `rotate3d`; string as two SVG strokes with a shadow |

Rule for all of them: `overflow: hidden`, `opacity`, `filter`, `clip-path` and `mix-blend-mode` only on flat faces, never on a
`preserve-3d` element, or the object goes flat.

---

# Two more folds, built 26 December 2026: `FoldCrate` and `FoldTorch`

| File | What it is |
|---|---|
| `src/FoldCrate.tsx`, `src/FoldTorch.tsx` | the two engines; **the full props list is the comment at the top of each** |
| `src/FoldParts.tsx` | small helpers both share (audio, lead-in clip, checks, the loop-through ending). `FoldStrip.tsx` was not changed |
| `fold_crate_test_props.json`, `fold_torch_test_props.json`, `fold_torch_half_test_props.json` | working examples, placeholder pictures and words, never publish |
| `make_fold_variant_tests.py` | writes those files and their media, including the `still` picture a clip stops on. Copy its helpers for a real job |
| `public/fold/film_grain.png`, `desk_blotter.png` | grain and desk, made by `make_torch_textures.py` next to them |

```
npx remotion render src/index.ts FoldCrate <out.mp4> --props=<file>.json --crf=15 --concurrency=3 --log=error --browser-executable=<wrap.sh>
npx remotion render src/index.ts FoldTorch <out.mp4> --props=<file>.json --crf=15 --concurrency=3 --log=error --browser-executable=<wrap.sh>
```
On this Mac 18 s takes about 20 to 45 s (crate) and 30 to 70 s (torch), slower when another render runs. File size: crate 26 MB; torch 66 MB, because of the grain.
Bad timing stops the render with one message that lists every fault.

## FoldCrate: pairs of doors
- `layers[]`: FoldStrip panels plus `openAt`, `openFrames` (38), `form`, `latchY`, `tab`. The last layer has no `openAt`: it is the tray.
- `form`: `fields` go in boxes on any layer with `form`; `blank` sits in the strip above the doors, in view from frame 0, and is typed at `typeAt`.
  In the refold the typed slip is drawn out sideways, and the clean copy under it is frame 0. Not a claim that a real form had a blank.
- `stamp`: our own ink mark, on the strip or on a layer. `refold` {at, frames 54, stagger 6}: allow 60 for three pairs.
- Still unopened = index tabs above the doors, and longer sheets showing under them.
- Place things in layer px: screen x = 80 + 0.885 x, y = 518 + 0.885 y. Read area x 20-890, y 10-810.

Limits
- **The seam at x = 520 cuts whatever crosses it.** Not checked. On layers with doors keep words left of about 500 (56 px type: 13 letters) and faces off it.
- A clip on a layer with doors needs `media.still` (its last visible frame). Layer 0 takes one clip only. Windows on such a layer hold photos.
- The push-in lifts the small label over the blank line a few px above y 288 by the end of a layer. The typed line itself stays inside.
- Doors are stiff board. The part of the swing past 90 degrees is mostly off screen; what stays is a strip of blue carbon at each side.
- Tested with four layers and one inner clip. Not tested: an opening clip on layer 0, more than four layers, `window` on a layer.

## FoldCrate full: frame-filling doors behind a cargo shutter (`"layout": "full"`)
Code: `src/FoldCrateFull.tsx` (props are listed at its top). Without `layout` the crate above is drawn as before.
- Every position is in **screen px**. Words go in x 48-888, y 470-1500. The slip (blank line, "Our illustration", whose account it is) always sits at y 288-460.
- `shutter`: the opening shot. A huge label, a blank line with a blinking cursor, one short printed line. It is about 145 px up at frame 0 and still rising, runs up at `openAt`, comes down at `closeAt`.
- `pages[]`: each picture or clip fills the frame and leaves by `exit`: `doors` (a pair), `side`, `hatch` (top hinge) or `shutter` (rolls up). `insets` are prints that land on a page and may leave again (`until`).
- `media.hold: [[from, to]]` stops a clip for that time and then lets it go on: used when a story says something stopped. `push` moves the camera in meanwhile, so that the page is not still.
- `band` is a soft dark strip behind words on a busy picture; `scrim` darkens top and bottom.
- Loop: no refold and no push-in. The shutter shuts over the last page, the first page is put back behind it unseen, and it is rising again 12 frames before the end. Zoom, sway and cursor run in whole turns of the Short, so any `durationInFrames` works.
- The render stops if a page leaves too early, words start left of x 48, run into the slip or go below y 1500, or a credit is under 24 px. **Not checked: the right edge (x 888), and words against prints. Look.** Anton is about 0.46 x size per letter, the italic serif about 0.45.
- Measured join (unencoded render, SSIM): see the project's report. Render with `--muted` and mix the sound in PCM (`finish.py`), so the join is exact to the sample.

## FoldTorch: a letter under a torch
- `page.src` is the real scan. Our filter only makes it grey and raises contrast. `sources` are typed on separate slips, so nothing of ours looks like part of the document.
- `folds`: `top`, `bottom`, then `side`. `side.mode: 'leaf'` turns the first sheet over and shows `under` (the memo really has two pages).
  `'half'`: one page folded in half first; until the side opens only the blank reverse shows, so the text can be read only after the third fold.
- `torch.keys` [{frame, x, y, r, zoom}] in page px. `zoom` 1.4 to 1.7 leans in so that the typed words are big enough for a phone.
- `insets` (photos and clips) sit on the page or on the reverse faces, with `lit` 0-1 for how far they escape the dark. Their `lines` share that light.
- `horizon`: a photo cut at its own horizon line, laid with that line on the `upper` or `lower` crease. Page 2 of the memo is empty below the lower crease, so nothing is covered.
- Refold: 78 frames. The light narrows by itself to `torch.point`, the letter shuts, and the light opens to frame 0. Add small-`r` keys before it for the silence, and take the music to 0 there.
- Page open: screen x = x + 20, y = y + 190. Read area x 28-868, y 98-1058 (zoom 1).

Limits
- The scan's typing is small: without `zoom` it is about 20 px high. With it, the line ends run out of the frame.
- A clip on a page may not cross a crease (checked). A clip on the sheet that turns needs `media.still`. `horizon` takes photos only.
- The lower 40 % of the frame is dark for most of the piece. `prints` on the desk help.
- Grain changes every second frame and costs bitrate; YouTube will smear some of it. `grain: 0` turns it off.
- `half` mode was checked in stills only. Not tested: clips on pages or on the bottom flap, `camera.keys`, a phone.

## Loop, measured on the test renders (SSIM of frame 0 against the last frame; in brackets, against frame 1)
Crate 0.960 (0.963). Torch 0.975 (0.962) without grain, 0.811 with grain, since the grain differs by design.

## Loop through: the ending without shutting (`FoldCrate` and `FoldTorch`)
Give `loop` in place of `refold` (both together is an error). The last sheet carries the opening picture; the camera moves into it until it fills the frame, and the next frame is frame 0.

```
"loop": {"pullBack": 36, "pushIn": 40,
  "fill": {"x": 30, "y": 456, "w": 980, "h": 984, "focus": [0.42, 0.5], "zoomRate": 0.024,
           "media": {"type": "image", "src": "jobs/<slug>/opening.jpg", "objectPosition": "50% 50%"},
           "lines": [{"text": "The opening line", "at": 0, "x": 232, "y": 800, "size": 50, "shade": 0.65}]}}
```
Setting it up
1. Describe the opening picture and its words **only in `loop.fill`**. The engine draws them on both sheets: crate = layer 0 and the last layer, same place; torch = the closed letter (`reverse.top`) and the last sheet (`under`, or `page` in `half` mode; place it with `fill.last`).
2. Leave that area empty in the first and last sheet. Other things go beside it; the check names anything that is in the way.
3. The part that fills the frame is the largest 9:16 box inside the picture, placed by `focus`. Taller boxes are enlarged less. Lines with `at: 0` must sit inside it (not checked).
4. `durationInFrames` is free. The first fold may start at `pullBack`; the last fold, typing and stamps must be done `pushIn` frames before the end.
5. No `zoom` on the picture: one straight zoom (`zoomRate`, share of the size per second) runs from the last sheet's first frame through the join. For 6 frames each side nothing else moves.
6. A clip needs `trimBefore` of at least the frames for which the last sheet is in view (the check gives the number). Use `playbackRate` 1.

7. (Added 26 December 2026, version 2 of the Moon Short) `loop.hold`: frames the opening picture stays full before the pull back (default 6). `FoldTorch` only: `loop.push` (extra slow zoom in the hold, 0.06 = 6 %), and `until` on any line or source slip: it fades out by that frame, so that credits never leave the frame half read.

Crate: the latch of layer 0 must lie outside that part (`latchY`). If the part crosses the middle, the seam is left out at first and comes in during the second half of the pull back.
Torch: the closed letter is only 410 px high, so the picture is enlarged about 5 times. Use a picture 3500 px wide or more, lines of 10-14 px for the opening, and larger lines beside it for the normal view.
The torch, dust and sway settle by themselves; the grain keeps its rhythm over the join.

Added for Short 03, version 3 (`FoldTorch` only, all optional): `torch.dark` 0.74-0.8 with `torch.desk` 1.3-1.5 keeps the desk visible on a phone; `prints[].lit` works as `insets[].lit`. With `loop`, a flat sharp copy of the opening picture fades in over the 8 frames before the camera stops and out over the first 8 of the pull back, because the browser otherwise turns soft words sharp in a single frame.

Test files: `fold_crate_loop_test_props.json`, `fold_torch_loop_test_props.json` (placeholders, never publish).

Measured (SSIM of last frame against frame 0; in brackets, ordinary neighbours): unencoded stills, crate 0.9872 (0.9871), torch without grain 0.9928 (0.9936-0.9946).
In the finished file the join also carries the encoder's step from its last frame to a fresh key frame: crate 0.965 (0.983) at crf 14 and 0.976 (0.983-0.985) at crf 6; torch without grain 0.986 (0.993-0.994) at crf 14.
The defaults in `src/Root.tsx` hold a refold marked `fallback`, which gives way when a job has `loop`.

# `RoomWalk`: one walk through yellow rooms in real 3D (built 26 December 2026)

Not a fold. `src/RoomWalk.tsx` (drawing), `src/roomWalkCore.ts` (rooms, camera, checks, prop types), `src/roomWalkEntry.ts` (registers it alone). Example: `room_walk_test_props.json` (placeholder words and pictures, never publish).

```
npx remotion render src/roomWalkEntry.ts RoomWalk <out.mp4> --props=room_walk_test_props.json --crf=14 --concurrency=3 --log=error --browser-executable=<wrap.sh>
```
`src/index.ts` has it too, but that entry loads Google fonts over the network. RoomWalk uses Futura Condensed ExtraBold from macOS. Renderer: `angle`, from `remotion.config.ts`. 10 s renders in about 13 s.

- `rooms[]` in walking order, in metres: `left`, `right`, `length`, `light`, `tint`, `exit` {side front / left / right, at, width, height, door}. The next room is attached to the exit. Rooms that run into each other stop the render.
- `keys` in a room: [frame, metres walked in that room]. This is the only speed control; the path and the turns are smoothed from it. `camera.pitch`: [frame, degrees].
- `words[]`: `on` wall, carpet, door, sign or ceiling; `lines` (text, or {text, color}); `width` x `height` of the block, which the lines fill; `read` [from, to], at least 29 frames. The render stops if a word leaves x 48-888, y 288-1500 or is under 44 px in that time.
- `showAt`: door and wall words can come up line by line. Use it when two texts would be in view together. A number below 0 in the first room means its copy at the end of the walk.
- `pictures[]`: `on` doorway (fills an opening) or wall (framed), `src` under `public/`, `focus`, `credit` (printed strip). Without `src` a marked placeholder is drawn. Readability of pictures and credits is not checked.
- `openings[]` makes a side room by itself. `decor[]`: `boxes`, `cone`. `colors`, `track`, `supersample` (2 = drawn at double size).
- Loop: after the last room comes a copy of the first one, so frame D is frame 0. Straight walking at the join looks best. The camera must keep 0.4 m from walls and doors, or the render stops.
- `"debug": true` shows the safe box and turns the checks off.

Added for a whole Short (38 s renders in about 40 s):
- `mood`: `keys` [frame, 0 dim to 1 full], `gain`, `sat`, `fog`, `fogColor`. Keep the value equal at both ends. Room: `height`, `flicker` [[frame, depth, spread]] (depth under .15).
- Words: `hideAt`, `plain` (carpet paint without tape look), line `share` (part of the block width). `showAt` works on all.
- Pictures: `creditSize` (metres; credits are now checked, 24 px and 45 frames in `read`; "\n" makes a second row), `title`, `showAt`, `hideAt`, `fade`, `draw`: `page`, `loading`, `stain`.
- Exit: `drop` {at, frames, panels} (the front wall is cut at the given places and tips away in panels), front exits with `at` + `from` (camera drifts sideways). Openings: `deep` (corridor of n rooms).
- `tracks[]`: tape track with kerbs, `show` [[clock, from, to]], `cars[]`. Decor: `flag`, `showAt`.
- A second camera style: `camera.dolly` [[frame, metres]] pushes the camera straight ahead in the first room on top of the route and may go back (the loop turns round inside a picture); pictures take `keep`, `off`, `swing` [[frame, degrees]] and `draw: label` (credit strip only); words take `off`; decor `drip`.
