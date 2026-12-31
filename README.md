# OddaLab website

A site for residential developers: what OddaLab does, how a tour is made, and a demo request. One page in two parts.
**Part 1** is a film that the visitor plays by scrolling: from the river to a city residential complex, through its court, up the
facade and into an apartment that turns from raw concrete into a finished home, until night falls over the city. From the first
screen on, and again at the end, the visitor can also walk through the apartment alone. **Part 2** is the content: the
product, how it works, about us, contact and the demo request. The menu leads to every part of it from the start.
English and Georgian are both included.

| Folder | What it is |
| --- | --- |
| `site/` | The website. Vite and plain JavaScript, with no framework and no library. |
| `blender/` | The complex, the apartment and the city, their light and the camera's path, as scripts. |
| `tools/skill/` | The scroll-3d-building skill as provided. This version of the site does not use it. |

## Run it

```
cd site
npm install
npm run dev        # http://localhost:5173
npm run build      # writes site/dist
```

`site/dist` is a plain static site with relative paths, so it runs on any static host and in any sub-folder.
`.github/workflows/deploy.yml` on `main` builds the site and publishes it to GitHub Pages on every push to `main`. The same
workflow puts the branch `claude/scroll-experience` under `/next/`.

## Before it goes live

1. **Where requests go.** `site/src/config.js` is empty. Set `formEndpoint` (a URL that accepts a JSON `POST`) or `email`.
   Until then the form tells the visitor plainly that the request was not sent. `phone` and `address` appear once filled in.
2. **Search engines.** The page carries `<meta name="robots" content="noindex">` while it is a preview. Take it out.
3. **Logo.** `site/public/brand/logo-lockup.webp` was taken from the brand book PDF. Replace it with the source SVG.
4. **Georgian copy** has not been read by a Georgian editor. It lives in `site/src/i18n.js`.
5. **The building is a sample** and is labelled as one. Prices, floors and availability are labelled as examples.

## How the film works

There is no 3D scene in the browser. The film was rendered beforehand with a path tracer (Blender Cycles), which is what gives it
real light, soft shadows and reflections: 540 pictures for wide screens and 320 for upright ones, each in two sizes: a small one for
the movement and a sharp one (3,200 or 1,080 pixels wide) for the eye that stops. A frame costs the same whatever the scene holds.

- **First everything is loaded, then the page opens.** The small pictures lie together in a few files (`s/`, `q/`: 66 and 21 MB), which
  `site/src/home/loader.js` waits for behind a wall with a window: about 8 seconds on a line of 75 Mbit/s. They stay in the browser
  (Cache Storage), so a second visit opens at once. "Start now" appears after 5 seconds, and nobody waits longer than 25. Who comes to a
  part of the page (`#about`) or uses the menu does not wait at all. The sharp pictures follow in the background, the nearest first.
- `site/src/home/reel.js` keeps the pictures near the screen unpacked, takes the sharp ones where one goes slowly or stops, and draws any moment in between: both
  neighbours are bent along the way every point goes (`flow-*.webp`) until they lie on each other, so there is no double image. While the room is made every board goes its own way: there
  `blender/src/motion.py` works out from the camera, the depth and the pieces themselves where everything comes from (`m/`, `n/`).
- `site/src/home/home.js` reads how far the page is scrolled and smooths that one number. `AT` says at how many screens of scroll
  the camera passes which place, `CAPS` when each caption comes and goes. When nothing moves, nothing runs.
- **The room is built in front of the visitor.** `blender/src/assemble.py` cuts the finished apartment into its slabs, boards, rings and
  pieces of furniture and flies each one to its place; nothing is faded in. The clouds of the opening (`clouds.py`) are computed over the
  rendered pictures, so they can be changed without rendering again.
- **The title stands behind the towers.** The first pictures carry in their alpha channel where the sky is; the title is drawn only there.
- **Floors** marked on the tower come from `site/src/home/floors.json` (`blender/src/floor_marks.py`).
- **Walking by yourself** (`site/src/walk/visit.js`) is loaded when it is asked for. There are 18 places to stand in, two or three
  steps apart, at sunset and at night. Each has a picture of everything round it and a map of how far away that is
  (`site/public/film/places`). On the way from one place to the next the view is worked out from both pictures.
- **Less motion.** With `prefers-reduced-motion`, data saving, or without WebGL 2, the film stands still: one picture for each
  caption, from `site/public/film/still`. Without scripts everything can still be read.
- **Versions.** Files keep their names and every address carries the mark of its version (`vite.config.js`), so that right after
  publishing no browser mixes old files with new ones. The film has a mark of its own: new words do not send anyone for the film again.
- `?debug` puts `window.__film` and `window.__visit` in the console.

## The design

- **One idea.** The visitor stands in the home before it is built. The film carries the page; the words stay few and stand still.
- **Colour** comes from the materials: travertine, oak, ink, ivory, leaf green, and one ember tone taken from the low sun.
  There is no light blue: the clear part of the sky turns to the rose grey of dusk.
- **Type.** Fraunces and Noto Serif Georgian for headlines, Google Sans for everything else, all under the SIL Open Font License
  (texts in `site/public/fonts`). The tokens are at the top of `site/src/styles.css`.

## The scene

`blender/film.json` says what is rendered. Pushing the branch `claude/film-render` starts `.github/workflows/film.yml`, which
renders it on twenty machines at once and keeps the results in a draft release. `blender/run.sh` has every step in its order.

| Script in `blender/src` | What it does |
| --- | --- |
| `assets.py`, `sky.py`, `textures.py` | Skies, some materials and plants from Poly Haven (CC0); the evening sky without its own horizon; travertine, limewash, cloth and water. |
| `build_complex.py` with `complex.py`, `court.py`, `city.py`, `stage.py`, `interior.py`, `plan.py` | The towers, the court, the river and the city, the raw room and the finished apartment, and the scene file. |
| `flight.py`, `places.py`, `stills.py` | The camera: the film picture by picture, the places to walk to by oneself, the single pictures of part 2. |
| `parts.py`, `cine.py` | Split the work between machines; render to linear EXR files with depth. |
| `look.py`, `post.py` | Haze, glow, exposure and colour. The mood of the film is set here and in the `look_` of each picture, without rendering again. |
| `motion.py` | How every point of the room moves between two pictures while it is made. |
| `film_pack.py`, `walk_pack.py`, `panes.py`, `floor_marks.py` | Develop and pack everything for the page. |

To show one of OddaLab's own buildings, open it in Blender in place of the sample, set the path in `flight.py`, and run the steps
from there on. The page does not change.

## Checks

```
cd site && npm run build && npm run preview
npm run checks                    # in another terminal; needs Playwright (npm i -D playwright && npx playwright install chromium)
```
