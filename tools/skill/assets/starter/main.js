import { createScrollScene } from './scroll-rig.js';

const section = document.querySelector('.scroll3d');

const hero = await createScrollScene({
  section,
  base: './hero/',          // stops.json + scene.glb from scripts/export_scroll_scene.py
  vhPerSecond: 60,          // 10 s of timeline -> 600vh of scrolling (+100vh for the stage itself)
  background: '#dfe6ea',    // or null for a transparent canvas over the page background
  onStop(name) {
    // a place for things CSS can't do: swap the header theme inside, start loading the interior, analytics…
    document.documentElement.dataset.heroStop = name;
  },
});

// `hero` is null when the page fell back to the static layout.
if (hero) {
  // Example: buttons or nav links can jump to a stop
  // document.querySelector('#see-inside').addEventListener('click', () => hero.scrollToStop('inside'));
}
