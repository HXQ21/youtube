// Frame maths of the "dissolve" transition in FoodAssembly (2026-11-29 spec T03). Pure, no React, so the tests run it
// on bare Node (tests/food.test.mjs imports this .ts file with Node's type stripping).
//
// A dissolve overlaps two pictures for DISSOLVE frames centred on the cut. scripts/lib/film.mjs renders a handle of
// DISSOLVE_HALF extra frames on both sides of that cut: the incoming picture starts `start` frames before its first
// timeline frame, the outgoing one holds `tail` frames after its last. The overlap on each side is the smaller of the
// two handles, so a picture is never stretched past its file and never shifted in time:
//   file frame shown at timeline frame f = (start ?? 0) + (f - from)        (sync error 0 frames, every frame)
export const DISSOLVE = 12;
export const DISSOLVE_HALF = DISSOLVE / 2;

export type DissolveShot = { a: number; b: number; transition: string };
export type DissolvePicture = { from: number; frames: number; start?: number; tail?: number };

/** overlap (frames on each side) of the dissolve at the cut on frame `at`; 0 = a plain cut */
export const dissolveHalf = (shots: DissolveShot[], pictures: DissolvePicture[], at: number): number => {
  if (at <= 0) return 0;
  const into = shots.find((s) => s.a === at);
  if (!into || into.transition !== "dissolve") return 0;
  const inP = pictures.find((p) => p.from === at), outP = pictures.find((p) => p.from + p.frames === at);
  if (!inP || !outP) return 0;
  return Math.max(0, Math.min(DISSOLVE_HALF, inP.start ?? 0, outP.tail ?? 0));
};

/** where picture p sits: <Sequence from={seqFrom} durationInFrames={dur}> with <OffthreadVideo startFrom={startFrom}> */
export const pictureWindow = (shots: DissolveShot[], pictures: DissolvePicture[], p: DissolvePicture) => {
  const pre = dissolveHalf(shots, pictures, p.from), post = dissolveHalf(shots, pictures, p.from + p.frames);
  return { pre, post, seqFrom: p.from - pre, dur: pre + p.frames + post, startFrom: (p.start ?? 0) - pre };
};

/** opacity of picture p at frame f. Only the incoming picture fades (0 -> 1 across its 2 * pre overlap frames); the
 *  outgoing one stays opaque underneath until it ends, so the frame never dips toward the paper background. */
export const pictureAlpha = (pre: number, p: DissolvePicture, f: number): number => {
  if (pre <= 0 || f >= p.from + pre) return 1;
  return Math.max(0, Math.min(1, (f - (p.from - pre) + 0.5) / (2 * pre)));
};
