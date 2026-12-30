# Techno Glazing Ltd website: project understanding

Audit date: 30 December 2026. No existing file was modified. See also [HERO_ANIMATION_ANALYSIS.md](HERO_ANIMATION_ANALYSIS.md).

**How to read this.** Statements come from the source code or from runs in headless Chrome, unless marked:

- **(Inferred)**: follows from the code but was not observed.
- **(Unknown)**: cannot be determined from the project.

Line numbers refer to the files as they were on the audit date.

## 1. Technology stack

| Area | What is used |
|---|---|
| Markup, style, script | Plain HTML, CSS and JavaScript. No TypeScript |
| Framework or libraries | None |
| Fonts | Google Fonts: Bricolage Grotesque 600, Hanken Grotesk 400 and 600 |
| Package manager, build, tests, linting | None |
| Server code, database, API | None |
| Deployment configuration | None found. Hosting is **(Unknown)** |
| Version control | No `.git` folder |

## 2. Folder structure

```
index.html            the only HTML document
styles.css            all styling
app.js                all behaviour
config.js             most wording and picture names (window.SITE)
assets/
  film/               f-0001.jpg to f-0091.jpg, manifest.json
  room/               24 JPEG pictures
  logo/               mark.png, word.png
docs/                 added by this audit
```

## 3. Entry points and relationships

`index.html` loads `styles.css` and Google Fonts, then `config.js`, then `app.js` at the end of `<body>`. An inline script adds the class `js` to `<html>`.

`app.js` has two self-contained blocks:

| Lines | Responsibility |
|---|---|
| 1-70 | Helpers, picture loading (`find`, `picture`, `framed`), scroll reveal |
| 72-185 | Fills the page from `config.js` |
| 187-462 | Hero and header state |
| 464-510 | Visit form |
| 511-567 | Page switching and mobile menu |
| 568-586 | Shutter, initial page display |
| 588-635 | Custom cursor |

There are no component files. A "component" is a block of markup in `index.html` or a DOM builder in `app.js`, plus rules in `styles.css`.

## 4. Pages and sections

One document holds five views (`data-view` attributes). Only one is visible at a time.

| Route | Sections in order | Markup (`index.html`) | Script (`app.js`) |
|---|---|---|---|
| `#home` (default) | Hero; "Homes and businesses" door cards; promise band | 31-61 | 86-87, 187-462 |
| `#residential` | 12 services with picture panel; "Living room concepts" | 62-83 | 103-164 |
| `#commercial` | 5 venue cards; 10 services with picture panel; shutter | 84-115 | 119-170, 568-582 |
| `#about` | Intro and three-row fact list; four steps; three materials | 116-145 | 77-101 |
| `#contact` | Text, phone number, site visit form | 146-181 | 75, 172-185, 464-510 |

Header: `index.html` 17-28. Footer: `index.html` 184-190. Page transition panes: `index.html` 16.

## 5. Features and the files responsible

| Feature | Script | Styles (`styles.css`) | Behaviour |
|---|---|---|---|
| Header | `app.js` 409-415 | 208-262, 810-814 | Transparent over the hero, solid elsewhere |
| Mobile menu | `app.js` 522-526, 560-561 | 829-839 | Full screen at 760px and below; Escape closes |
| Routing | `app.js` 513-567 | 820-827 | `hashchange`; unknown names show Home |
| Door cards | none | 884-893, 913-914 | Widen and zoom on hover |
| Service lists | `app.js` 117-164 | 894-920 | Hover, focus or click selects; inline picture on phones |
| Picture reveal | `app.js` 50-70 | 164-172 | Once, via `IntersectionObserver` |
| Recent work | `app.js` 103-115 | 581-596, 816 | Shown only if a picture loads |
| Shutter | `app.js` 568-582 | 844-852 | Opens with scroll; button holds it open or closed |
| Visit form | `app.js` 464-510 | 598-704 | Validates name and phone, then opens a `mailto:` link |
| Cursor | `app.js` 588-635 | 871-881 | Mouse users without reduced motion |
| Hero | see the hero document | | |

### Navigation and links

- Header: Home, Residential, Commercial, About, Contact, Site visit (goes to `#contact`).
- Home door cards go to Residential and Commercial. The final hero caption links to `#contact`.
- External: `tel:+447586332436` and the Instagram profile `techno_glazing` (not checked for availability).
- All internal links point to an existing view.

## 6. Design system

Defined in `styles.css` 3-44.

| Token | Value |
|---|---|
| Page background / text | `#0b0b0c` / `#f2f1ee` |
| Accent / accent hover | `#ffffff` / `#d9d8d4` |
| Light sections (band, contact, footer) | `#f2f1ee` background, `#0b0b0c` text |
| Error | `#a3371f` |
| Text over hero | `#f4efe4` |
| Headings | Bricolage Grotesque 600, tracking -0.035em, leading 0.94, scale 0.9 |
| Body | Hanken Grotesk, 17px (16px at 760px and below), line height 1.55 |
| Corners | 3px |
| Page padding | `clamp(20px, 4.4vw, 76px)` |
| Content width | 1360px maximum |
| Header height | 68px (58px at 760px and below) |
| Easing | `cubic-bezier(0.2, 0.7, 0.1, 1)` |

## 7. Responsive behaviour

| Width | Changes |
|---|---|
| Above 1000px | Full layout |
| 1000px and below | Hero stage list hidden; process steps in two columns |
| 760px and below | Mobile menu; single columns; stronger hero shading; service pictures move into rows |

No horizontal overflow at 1440x900, 820x1180, 390x844 or 844x390.

## 8. Asset inventory

| Files | Pixels | Size | Used by |
|---|---|---|---|
| `film/f-0001.jpg` to `f-0091.jpg` | 1600x900 | 12.4 MB | Hero |
| `film/manifest.json` | n/a | 14 bytes | Hero (`{"count": 91}`) |
| `room/stage-1.jpg`, `stage-6.jpg` | 1920x1072 | 0.68 MB | Hero fallback, and Residential services |
| `room/about.jpg` | 1040x1300 | 0.24 MB | About, and both service lists |
| `room/detail-1.jpg` to `detail-3.jpg` | 1040x1300 | 0.61 MB | Materials; `detail-3` also Commercial services |
| `room/home-1.jpg` to `home-3.jpg` | 1600x1067 | 0.68 MB | Recent work |
| `room/svc-ceiling`, `conservatory`, `fencing`, `floor` | 1000x750 | about 0.4 MB | Services |
| `room/svc-garage`, `home`, `hotel`, `kitchen`, `office`, `outside`, `pub`, `restaurant`, `shop`, `wardrobe`, `washroom` | 1200x900 | about 1.4 MB | Services, venue cards, door cards |
| `logo/mark.png`, `word.png` | 475x479, 484x66 | 17 KB | Header, footer, transition |

- No videos, 3D models, icon files, local fonts or favicon.
- All room pictures are referenced.
- The pictures carry no embedded metadata. The footer calls them computer-generated concept visuals. Their source and licence are **(Unknown)**.

## 9. Dependencies

The only external runtime dependency is Google Fonts (`fonts.googleapis.com`, `fonts.gstatic.com`). There are no installed packages, so there are no unused ones. There are no animation libraries.

## 10. Run and verification results

The site was served by a temporary local static server outside the project.

| Check | Result |
|---|---|
| Install dependencies | Not applicable: none |
| Production build | Not applicable: no build step |
| TypeScript check | Not applicable: no TypeScript |
| Automated tests | None exist in the project |
| JavaScript syntax (`node --check`) | `app.js` and `config.js` pass |
| Uncaught script errors | None seen |
| Console errors | 404s for missing hero stills only (see 12) |
| Missing assets | `stage-2` to `stage-5` |
| Viewports | All five routes at the four sizes in section 7; no-JavaScript checked at default size |
| Behaviour | Mouse wheel, stage list click, shutter, reduced motion, form validation, unknown routes, film-missing fallback, opening from disk |
| Not tested | Real phones or tablets, Safari, Firefox, Edge, screen readers, live hosting |

## 11. Performance

Measured on the Home page, local server, no cache:

- About 16 MB transferred and about 140 requests, at all four viewport sizes.
- All 91 film frames load on every device.
- All 15 service pictures and the other views' pictures load although hidden.

Other points:

- JPEG only, one size per picture; no `srcset`.
- **(Inferred)** If the browser kept all frames decoded, they would need about 500 MB.
- The canvas enlarges 1600x900 frames about 1.9 times on a 390x844 phone at 2x density, and about 2.6 times on an 820x1180 tablet (calculated).
- Hosting compression and caching are **(Unknown)**.

## 12. Technical issues and risks

### High

1. **The form sends nothing.** `email` is empty (`config.js` 7), so the visitor is asked to phone.
2. **No "Site visit" button at 760px and below** (`styles.css` 837).
3. **Heavy first load** (section 11).
4. **Portrait crop.** A 390x844 screen shows about 26% of each frame's width.
5. **No version control.** There is no history to roll back to.

### Medium

6. Phone landscape: the hero's 480px minimum height (`styles.css` 276) cuts off the final button.
7. Without JavaScript the hero is blank, much text is empty and four views are unreachable.
8. All views share one URL and title, which limits search ranking.
9. Page changes do not move focus, update the title or announce themselves.
10. 16 requests return 404 on each Home load (`stage-2` to `stage-5`, four extensions each).
11. A missing picture shows developer text to visitors (`app.js` 229, `styles.css` 160-163).
12. Opened directly from disk (`file://`), the film does not load.
13. **(Inferred)** Mobile toolbars may cause jumps: CSS uses `vh`/`dvh`, the script uses `innerHeight`, and every resize resets the canvas.

### Low

14. Only Home has an `h1`; no skip link, although `.skip` is styled.
15. All six hero captions are exposed to screen readers while invisible.
16. The mobile menu does not trap focus.
17. The inactive stage list is faint over pale frames (visual observation; contrast not measured).
18. No favicon, social preview tags, sitemap or structured data.
19. Unused CSS (`.skip`, `.drawing`, `.footer-mark`, `.mark small`), unused settings (`brand`, `sub`, `visit.sizes`), overridden padding rules and out-of-date comments.
20. Frames 90 and 91 are downloaded but never shown.

### Content and compliance, for the owner to confirm

- No company number, registered office or privacy notice was found. UK limited companies must show registration details on their website.
- The name says "Glazing", but no window or glazing service is listed.
- The email subject says "Free visit request"; the pages never say visits are free.
- Google Fonts sends visitor IP addresses to Google.
- Some service pictures are basic 3D renders, unlike the photo-style living room.
