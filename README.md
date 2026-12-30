# OddaLab website

A site for residential developers: what OddaLab does, how a tour is made, and a demo request. The main page is one
walk through a sample building. It starts at the pond in late sun, goes up to an apartment, through its living room,
kitchen and bedroom, and out onto the terrace at dusk. The visitor walks it by scrolling, and the text of the site stands
in it from the first screen on: slabs of travertine slide in beside the picture, as the walls of the house would.
A second page (`about.html`) has the team, the company and the contact. English and Georgian are both included.

| Folder | What it is |
| --- | --- |
| `site/` | The website. Vite and plain JavaScript, with no framework and no library. |
| `blender/` | The house, the apartment and the garden, their light and the camera's path, as scripts. |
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
2. **Search engines.** Both pages carry `<meta name="robots" content="noindex">` while they are a preview. Take it out.
3. **Logo.** `site/public/brand/logo-lockup.webp` was taken from the brand book PDF. Replace it with the source SVG.
4. **Georgian copy** has not been read by a Georgian editor. It lives in `site/src/i18n.js`.
5. **The building is a sample** and is labelled as one. Prices, floors and availability are labelled as examples.

## How the walk works

There is no 3D scene in the browser. The walk was rendered beforehand with a path tracer (Blender Cycles), which is what
gives it real light, soft shadows and reflections, and stored as a film of keyframes: 158 for wide screens, 119 for
upright ones. Every keyframe has three parts: its picture (AVIF), a small map of how far away everything in it is
(lossless WebP), and the exact camera.

`site/src/film/player.js` draws any point between two keyframes: it carries both neighbours to the new viewpoint by their
depth and joins them, on the graphics chip. So the walk is continuous at any scroll speed, nothing has to be lit or loaded
in the browser, and a frame costs the same whatever the scene holds. The first screen is an ordinary picture; the film takes
over when its first keyframe is there. A few keyframes of the whole walk are fetched first, and the ones between only as far
ahead as the visitor may get.

`site/src/story.js` reads one number, how far the page is scrolled, and smooths it with a spring that does not swing. The place
on the walk, the slabs and the middle of the picture all follow from that number in the same frame. Nothing is measured while
scrolling, and when nothing moves, nothing runs. If a machine cannot keep up, the picture gets coarser before the movement
gets slower.

- **Where each part stands** is `data-film` on its section in `index.html`: a place on the walk from 0 to 1. The page's scroll
  is laid out so that the walk rests there while the text is read. `data-film-upright` names another place for upright screens. `GAP` in `story.js` is the extra open film before a part.
- **The slabs** (`data-kind="wall"`) come from the side named in `data-side`. The picture's middle moves over to what the slab
  leaves free, as the shifting lens of an architectural camera does. On upright screens they come from below.
- **Floors** marked on the building are drawn over the film from `site/src/film/house.json`: the edge of each floor, and the levels.
- **Walking by yourself** (`site/src/film/visit.js`) is loaded when it is asked for. There are 18 places to stand in, two or three
  steps apart, each by day and in the evening. Each has a picture of everything round it and a map of how far away that is (`site/public/film/places`). At a place
  the picture is shown as it is; on the way to the next one the view is worked out from both, ray by ray, for the exact position of
  the eye. A click on the floor, the arrow keys, the button, the room names and the small plan all walk the same ways. Buttons with
  `data-look="living"` (or `kitchen`, `bedroom`, `terrace`) open it.
- **Without motion** (`prefers-reduced-motion`, data saving), without WebGL 2 or without scripts, the same page stands still:
  one picture for each part, from `site/public/film/still`.
- `?debug` in the address puts `window.__story` in the console.

## The draft with the film

`site/film.html` is a draft for the team, beside the two pages above: first a film that the scroll plays, from the clouds over
the city to the house and into the living room, then the website as a calm page. The menu leads to every part from the start.

- `site/src/draft/draft.js` reads how far the page is scrolled. `AT` says where each scene stands, in screens; `CAPS` when each
  caption comes and goes.
- The film is played by the same `player.js`. `film.json` in `site/public/film/draft/{wide,tall}` lists the flight (`air`), the walk that
  is there already, and the living room in raw concrete and finished but empty (`room`). `turns` are the places where a front runs
  through the room and changes one state into the next.
- `site/src/draft/overlay.js` uses three.js for what lies in front of the film: the flight through the clouds and the light round the floor.
- `blender/draft.sh` makes all of its pictures. `stage.py` holds the raw room, the hillside and the city; `site/tools/clouds.mjs` draws the clouds.
- `?debug` puts `window.__film` in the console. `node tools/film_checks.mjs` checks the built page: every scene, the menu, the form, phones,
  every width, walking by oneself, and the page without motion, WebGL or scripts.

## Change the words

English is in `index.html` and `about.html`. Each element has a `data-i18n` key; the Georgian line with the same key is in
`site/src/i18n.js`. Messages that only scripts show are in `messages` at the bottom of that file.

## The design

- **One idea.** The page is the house: its text is cut into slabs of the house's own stone. Their open edge has the curve of the
  terraces and carries seven contours, the mark of the logo, which is also carved into the living-room wall.
- **Colour** comes from the materials: travertine, oak, ink, ivory, leaf green, and one ember tone taken from the low sun.
  There is no blue. The page turns dark where the walk turns to evening.
- **Type.** Fraunces and Noto Serif Georgian for headlines, Google Sans for everything else, all under the SIL Open Font License
  (texts in `site/public/fonts`). The tokens are at the top of `site/src/styles.css`.

## The scene

`blender/run.sh` goes from nothing to the finished pictures. The steps can also be run one by one:

| Script in `blender/src` | What it does |
| --- | --- |
| `assets.py` | Downloads skies, some materials, plants and small things from Poly Haven (CC0). |
| `textures.py` | Makes the travertine, limewash, cloth and water. |
| `plan.py`, `building.py`, `interior.py`, `land.py`, `build.py` | The floor plan, the house, the apartment, the garden, and the scene file. |
| `path.py`, `turn.py`, `between.py`, `places.py` | The walk, keyframe by keyframe; the places to walk to by oneself, the ways between them, and the small plan. |
| `render.py` | Renders keyframes to linear EXR files with depth. |
| `finish.py`, `post.py` | Haze, glow, exposure and colour. The mood of the film is set here, without rendering again. |
| `panes.py`, `encode.py`, `rooms.py`, `stills.py` | Pack the film, the rooms and the single pictures for the page. The depth maps are simplified here so that railings, window frames and leaves stay whole while the camera moves. |

To show one of OddaLab's own buildings, open it in Blender in place of the sample, set the walk in `path.py`, and run the steps
from there on. The page does not change.

## Checks

```
cd site && npm run build && npm run preview
npm run checks                    # in another terminal; needs Playwright (npm i -D playwright && npx playwright install chromium)
```
