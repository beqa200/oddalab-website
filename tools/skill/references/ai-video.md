# AI-generated video (Higgsfield and similar) in this workflow

Tools such as Higgsfield generate short video clips from a prompt, an image or first/last reference frames, with
camera-move controls. They change quickly: check what the tool currently offers before planning around a feature.

## Why not for the building itself
- **It is a video, not a model.** It can't be orbited, entered at will, or have an apartment picked on it. A
  scroll-scrubbed clip is the frame-sequence approach with less control (`performance.md` § Frame sequence).
- **Geometry is invented.** Generators keep a building roughly consistent, not exactly: window counts drift,
  floors appear and vanish, interiors don't match the plans. For real estate that is a factual error about the
  product, and for a 3D studio's own site it shows the opposite of the skill being sold.
- **No shared camera.** The page needs the same camera for 3D, stills and content stops; generated motion can't be
  matched to a timeline frame by frame.

## Where it helps
- **Mood and atmosphere around the real model**: a looping sky, drifting clouds, a street with people, used as a
  background plate or in a different section, never as the building.
- **Marketing clips made from real renders**: give it stills rendered from the actual model (first and last frame)
  to get a short social teaser. Check every frame for invented details before publishing.
- **Early concept previews** to agree a mood or a camera move with a client before modelling starts, labelled as a
  sketch.

## Rules when using it
- Start from renders of the real model, not from a text prompt, whenever the building is in frame.
- Review frame by frame; discard clips where the building changes.
- Label generated footage that could be taken for the real building or a real view.
- Keep it out of the hero's loading path: clips are several megabytes and must not delay the headline or the 3D.
