# Hero animation analysis

Audit date: 30 December 2026. Companion to [PROJECT_UNDERSTANDING.md](PROJECT_UNDERSTANDING.md).

The current hero is a reference only. The intention is to replace it with an original design, not to reuse it.

## 1. Summary

A sequence of 91 still images is drawn onto a `<canvas>` in a pinned, full-screen panel. The scroll position chooses the image. There is no video, 3D model or animation library.

## 2. Files responsible

| File | Lines | Part |
|---|---|---|
| `index.html` | 31-41 | Hero markup |
| `styles.css` | 27-30 | Film colours |
| `styles.css` | 198-206 | Button over the film |
| `styles.css` | 264-418 | Layout, canvas, shading, captions, stage list, progress bar |
| `styles.css` | 734-736, 759-763, 791-800 | Responsive and reduced-motion rules |
| `app.js` | 187-462 | All hero logic |
| `config.js` | 9-67 | Stage text, film positions, fallback colours |
| `assets/film/` | | Frames and manifest |
| `assets/room/stage-1.jpg`, `stage-6.jpg` | | Fallback stills |

## 3. Step by step

### Start

1. The script sets `--n` to the number of stages (6), which sets the section height (`app.js` 202, `styles.css` 269).
2. It looks for `stage-1` to `stage-6` pictures in four file types (`app.js` 208-215).
3. It reads `assets/film/manifest.json` and starts loading frames: every 16th, then 8th, 4th, 2nd and the rest, six at a time (`app.js` 240-270).
4. It builds one caption and one stage list button per stage (`app.js` 351-379).

### Scroll control

1. The section is `100dvh + 5 x 100vh + 45vh` tall. `.build-pin` is `position: sticky`, so it stays on screen.
2. `position = distance scrolled into the section / window height`, limited to 0-5 (`app.js` 412).
3. The displayed value eases towards it: `1 - exp(-elapsed / 130ms)` each animation frame (`app.js` 417-434).
4. The wheel is **not** intercepted. It is normal page scrolling, so touch, keyboard and scrollbar work the same way.

### Position to picture

1. `filmFraction` maps the position to a point in the film using each stage's `at` value. The first and last 10% of each step are still (`app.js` 275-281).
2. The frame index is that fraction times 90. The two nearest frames are cross-blended (`app.js` 301-314).
3. If a frame is not loaded yet, the nearest loaded one is used.
4. The image is centre-cropped to fill the canvas, like `object-fit: cover` (`app.js` 292-297).

### The room transformation

The transformation is contained in the images. The code does not animate individual objects.

| Position | Film point | Approx. frame | Stage label | Caption title |
|---|---|---|---|---|
| 0 | 0 | 1 | Empty hall | Have a space in mind? Let's build it. |
| 1 | 0.267 | 25 | Floor and walls | Oak underfoot. Walnut on the wall. |
| 2 | 0.4 | 37 | Built-ins | Shelves built into the room. |
| 3 | 0.633 | 58 | Seating | Somewhere to sink into. |
| 4 | 0.8 | 73 | Light | Light at every height. |
| 5 | 0.967 | 88 | Finished | Books on the shelves. Tea on the table. |

### Text and progress

- The active stage is the position rounded to a whole number. Its caption fades in (`styles.css` 306-322).
- The stage list marks completed and current stages. Clicking one scrolls to it (`app.js` 381-396).
- The bottom bar's width is position divided by 5.
- The last caption adds a "Request a site visit" button.

### Ending

Observed at 1440x900 with 100px wheel steps:

| Wheel steps | Scroll | State |
|---|---|---|
| 45 | 4500px | Finished, progress full |
| about 49 | 4905px | End of the 45vh hold; panel starts to move up |
| 63 | 6300px | Page content showing; header turns solid |

### The "10 seconds"

No timer or duration exists. About 10 seconds is how long a person takes to scroll the section at an ordinary pace. Faster scrolling finishes sooner.

## 4. Special cases

| Case | Behaviour |
|---|---|
| Mobile | Same frames and logic. No stage list. Heavy centre crop in portrait |
| Phone landscape | Final button cut off by the 480px minimum height |
| Reduced motion | No easing, frame blending or smooth jumps. Frames still change with scroll; captions do not animate |
| Film missing or `file://` | No frames; `stage-6` wipes up over `stage-1` with a soft edge (`app.js` 319-348) |
| A still missing | Flat colour, then a developer message |
| No JavaScript | Blank panel |

## 5. Ties to the rest of the site

Removing the hero carelessly would break these:

1. `measure()` (`app.js` 409-415) also sets the header's solid or transparent state, on **every** view.
2. `show()` (`app.js` 528-537) calls `onResize()`.
3. The listeners at `app.js` 458-462 drive items 1 and 2.
4. `find`, `make`, `clamp`, `reducedMotion` and `$` are declared above the hero and used elsewhere. `smooth` is used only by the hero.
5. `stage-1.jpg` and `stage-6.jpg` also appear in the Residential service list (`config.js` 89 and 93).
6. `--film-ink` is also the header's text colour (`styles.css` 220).
7. `.btn-film` is used only by the hero caption; `.btn` is shared.
8. `.bar.on-page` and `scroll-padding-top` depend on the header height.

## 6. Safe replacement plan

Proposal only. Each step needs approval.

1. Back up the folder or start a Git repository.
2. Screenshot all five views at desktop, tablet and phone sizes as a baseline.
3. Move the header state out of the hero into its own small function.
4. Build the new hero with new class names, script file and asset folder.
5. Produce original landscape and portrait artwork with clear usage rights.
6. Switch `index.html` to the new hero. Remove the old script and styles together.
7. Give the two Residential services replacement pictures, then retire `assets/film/` and unused stills.
8. Compare with the baseline; test wheel, touch, keyboard, reduced motion, slow network and all routes.

### Requirements to agree for the new hero

- Separate scenes for living room, kitchen, bedroom and office.
- Text present in the HTML, visible without JavaScript.
- First image shown immediately; later scenes loaded as needed.
- A size budget for desktop and for mobile.
- A defined reduced-motion version.
