# Taking the camera inside the building

Going from outside to inside is three problems at once: geometry (not clipping through walls), light (sunlit
exterior to dim interior) and weight (a furnished interior is often heavier than the whole exterior). Pick one of
these routes per project.

## Route A: one continuous path through the entrance (default)
The camera approaches the door, the door opens on the same timeline, and the camera walks in.
- Model the entrance for real: wall thickness, a door opening at least 1 m wide and 2.1 m high, a door leaf parented
  to a hinge empty so it can swing. The camera path must fit through the opening with margin.
- Camera at eye height (1.5–1.7 m) for the last third of the approach; keep it level and slow. Give the doorway
  stop a short hold.
- Near clip 0.1 m. If a wall or the door leaf still slices the view, the path is too close: move the path, don't
  shrink the near clip further.
- Tag the outside world `hide_from` the first inside stop, and interior furniture `show_from` the stop before the
  door, so each half is only drawn when it can be seen.
- Interior faces must exist: walls need inner faces (or double-sided materials), ceilings and floors need to be
  closed, or the visitor sees sky through the room.

## Route B: open the building instead of entering it
Lift the roof, slide a facade away, or separate the floors (all keyed on the timeline), and look in from above.
Easier than a walk-in, reads well for whole-floor layouts, and needs no believable interior lighting. Good as a
middle stop before Route A's walk-in, or instead of it.

## Route C: cross over to a separate interior
When the interior is its own heavy file (or a different level of detail):
1. On the stop before entering (`onStop`), start loading `interior.glb`.
2. Animate the exterior camera right up to the glass or door and stop there.
3. Cross-fade: fade a full-screen overlay (or the stage background colour) in over the last few percent of that
   segment, switch which scene is shown at the peak, fade out. The interior has its own camera clip continuing the
   timeline; keep both in one Blender file so the cut matches.
4. If the interior isn't loaded when the visitor arrives, hold on the still for that stop until it is.

## Light: outside to inside
A scene lit for daylight looks washed out or black indoors. Options, cheapest first:
- **Bake the interior** (lightmap or baked base colour) and show it with an unlit material: looks best, costs
  nothing per frame, and doesn't depend on the exterior light at all.
- **Ramp exposure and environment strength** between the door stop and the inside stop in `onProgress`
  (for example exposure 1.0 → 1.6, `scene.environmentIntensity` 1.0 → 0.5), like eyes adjusting.
- Windows: let the real exterior show through the glass rather than a painted backdrop, so the view matches what
  the camera saw on the way in.
- Avoid real-time shadows for the interior; if one is essential, render the shadow map once
  (`renderer.shadowMap.autoUpdate = false`).

## Field of view and feel
- Rooms need a wider view than exteriors. Because lens animation doesn't export, either choose one lens that works
  for both (24–28 mm), or widen `camera.fov` in `onProgress` while passing the door.
- Inside, move less and slower than outside: a 3 m push is a big move in a 5 m room.
- End on a composed frame (a window with a view, a furnished corner) and put the call to action there.
