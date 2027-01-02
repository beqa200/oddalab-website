# OddaLab website

A site for residential developers: what OddaLab does, how a tour is made, and a demo request. One page in two parts.
**Part 1** is a film that the visitor plays by scrolling: a dandelion leaves a hill above Tbilisi, flies down to a residential
complex, through its yard, up the brick facade and into a finished home. There it bursts in the draught. The camera goes on through
the rooms while the evening comes, and leaves the home at night. From the first screen on, and again at the end, the visitor can
also walk through the same home alone. **Part 2** is the content: the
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
real light, soft shadows and reflections: 743 pictures for wide screens and about 400 for upright ones. A frame costs the same
whatever the scene holds.

- **The movement is a video that is played by hand** (`site/src/home/tape.js`, WebCodecs, H.264). Every eighth picture stands for itself,
  so any place is reached within eight pictures, forwards and back, and the graphics card unpacks them all: the page only says which
  ones it wants next. There are two sizes, 2,560 pixels wide (`v/`) for large screens on a quick line and 1,920 (`u/`), and one for upright
  screens (`t/`). Where a browser has no such player, small single pictures (`s/`, `q/`) take its place.
- **First everything is loaded, then the page opens.** `site/src/home/loader.js` waits for the movement, or until what is still on its
  way will be there before even a quick visitor gets to it. It stays in the browser (Cache Storage), so a second visit opens at once.
  "Start now" appears after 5 seconds, and nobody waits longer than 25. Who comes to a part of the page (`#about`) or uses the menu does
  not wait at all. The sharp single pictures (`w/`, `p/`) follow in the background, the nearest first.
- `site/src/home/reel.js` lays the sharp picture on the screen where one stops, and draws any moment in between two pictures. What
  stands still is moved exactly as the camera moves, worked out from the depth of both pictures (`m/`, `n/`, made by `between.py`), so
  walls stay straight and no railing is seen twice. While the seeds fly, hundreds of things go their own way: there both neighbours
  are bent along the way every point goes (`flow-*.webp`).
- `site/src/home/home.js` reads how far the page is scrolled and smooths that one number. `TEMPO` says how
  many screens of scroll each part of the way takes, `CAPS` when each caption comes and goes. When nothing moves, nothing runs.
- **The title stands behind the dandelion and the town.** `sky-s/` and `sky-q/` say for each of the first pictures where the hills and the sky are; the letters are drawn only there.
- **Floors** marked on the tower come from `site/src/home/floors.json` (`singles.py floors`).
- **Walking by yourself** (`site/src/walk`) is loaded when it is asked for. One can go anywhere: arrow keys or W A S D, a click on the
  floor, the wheel, or a round pad for the thumb. `home.mesh` is the real shape of the home, `floor.json` says where one can stand
  (`floor.js`: sliding along walls, the way round the furniture). There are 54 panoramas, at sunset and at night, each with a map of how
  far away everything in it is. `stage.js` colours every point of the shape from the nearest panoramas that see it, so the light is the
  rendered one from every spot. Where one stands still a sharper picture (8,192 pixels all the way round, 5,120 on a phone) takes its place.
  The town behind the windows has two half panoramas of its own, taken in front of them. The balls of the lamps are drawn as true balls,
  and thin curtains as cloth one sees through. The eye gets used to a darker room as one comes into it (`used` in `places.json`).
- **Mending the rooms later.** When something small changes in a room, put its box into `MENDED` in `stands.py` and name the places that
  see it in `walk.json` (`mended`): then only that part of each panorama is rendered again, and `stands_pack.py` lays it over the old one.
- **Less motion.** With `prefers-reduced-motion`, data saving, or without WebGL 2, the film stands still: one picture for each
  caption, from `site/public/flight/still`. Without scripts everything can still be read.
- **Versions.** Files keep their names and every address carries the mark of its version (`vite.config.js`), so that right after
  publishing no browser mixes old files with new ones. The film has a mark of its own: new words do not send anyone for the film again.
- `?debug` puts `window.__film` and `window.__visit` in the console.

## The design

- **One idea.** The visitor stands in the home before it is built. The film carries the page; the words stay few and stand still.
- **Colour** comes from the materials: travertine, oak, ink, ivory, leaf green, and one ember tone taken from the low sun.
  There is no light blue: only the sky in the film is blue, as it is.
- **Type.** Fraunces and Noto Serif Georgian for headlines, Google Sans for everything else, all under the SIL Open Font License
  (texts in `site/public/fonts`). The tokens are at the top of `site/src/styles.css`.

## The scene

`blender/tbilisi/now.json` names what is rendered: `film.json` (the film) or `walk.json` (the places to walk to, and the single
pictures of part 2). Pushing the branch `claude/film-render` starts `.github/workflows/film.yml`, which renders it on nineteen machines
at once and keeps the results in a draft release. A machine that runs out of time goes on where it stopped when its job is run again.

| Script in `blender/tbilisi` | What it does |
| --- | --- |
| `assets.py`, `art.py`, `tiles.py`, `cloth.py`, `leafart.py` | Photo-scanned objects, materials and skies from Poly Haven (CC0); the rugs, paintings and photographs in the home; encaustic tiles; pillows and blankets; vine leaves. |
| `quarter.py`, `blocks.py`, `yard.py`, `land.py`, `city.py`, `trees.py`, `green.py`, `flora.py`, `meadow.py` | The four houses, the yard, the slope, the hills and the city round them, the plants, and the hill with the dandelion. |
| `home.py`, `rooms.py`, `props.py`, `more.py` | The home, room by room, what stands in it, and what only those see who walk by themselves. |
| `build.py` | Puts all of it into one scene file. |
| `flight.py`, `act.py` | The film: camera, light and dandelion for every place on the way; what moves. |
| `walkmesh.py`, `walkmesh_pack.py`, `spots.py` | The shape of the home for walking, where one can stand, and the best places for the panoramas. |
| `stands.py`, `singles.py` | The panoramas, and the single pictures of part 2. |
| `parts.py`, `film.sh`, `shoot.py` | Split the work between machines; render to linear EXR files with depth. |
| `pack.py`, `keep.py`, `between.py`, `stands_pack.py` | Develop and pack everything for the page. |

`blender/src` holds the tools these scripts share (light, haze and colour in `look.py` and `post.py`, render settings in `cine.py`,
packing in `film_pack.py`) and the scripts of the earlier sample building, which the page no longer shows.

To show one of OddaLab's own buildings, open it in Blender in place of the sample, set the path in `flight.py`, let
`spots.py` choose the places, and run the steps from there on. The page does not change.

## Checks

```
cd site && npm run build && npm run preview
npm run checks                    # in another terminal; needs Playwright (npm i -D playwright && npx playwright install chromium)
```
