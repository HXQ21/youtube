// Timeline types for the 2D assembly (no three.js). The timeline is built and validated by scripts/lib/timeline.mjs.
export type CameraSpec = string | { from: string; to: string; ease?: "linear" | "smooth" | "smoother" | "out" };
export type Transition = "cut" | "dip" | "whip" | "dissolve";
export type TLShot = {
  id: string; scene: string; a: number; b: number; startSec: number; chapter: string; camera: CameraSpec; params: Record<string, unknown>;
  light: string | null; legend: boolean; static: boolean; transition: Transition; claims: string[]; assets: string[];
  label: { text: string; claim: string } | null; seed: number;
  focus?: string | null; cameraBehavior?: "move" | "hold" | "orbit"; hold?: { settleFrames: number; holdFrames: number } | null; orbit?: { deg: number } | null; contact?: TLContact | null; note?: string | null;
};
/** contact_frame of a shot (absolute frame, `local` = frames after the shot start) and what visibly changes after it */
export type TLContact = { frame: number; sec: number; local: number; reaction: string; sfx: string[] };
/** trigger "contact": the sound starts on the shot's contact frame; "word": on a word of the narration */
export type TLEvent = { type: "sfx" | "action"; name: string; shot: string; sec: number; frame: number; gainDb: number; durSec: number | null; trigger?: "word" | "contact"; file?: string | null; lowpassHz?: number; lowpassAtSec?: number };
export type Timeline = {
  version: number; slug: string; format: "short" | "long"; timing: "aligned" | "estimated"; locale: string;
  fps: number; width: number; height: number; aspectRatio: string; totalFrames: number; durationSec: number;
  captions: boolean; labels: boolean;
  chapters: { id: string; title: string; startSec: number; endSec: number; startFrame: number; endFrame: number }[];
  segments: { id: string; chapter: string; text: string; startSec: number; endSec: number; startFrame: number; endFrame: number }[];
  words: { t: string; s: number; e: number }[];
  shots: TLShot[]; events: TLEvent[]; placeholders: string[]; assets?: Record<string, string>;
};
/** one finished picture clip laid on the film: `src` is a file under public/ (staticFile) or an http(s) URL; it covers
 *  timeline frames [from, from + frames), starting `start` frames into the clip; `tail` = frames the clip holds after
 *  them. start / tail are the dissolve handles film.mjs renders (src/edit/dissolve.ts) */
export type Picture = { src: string; from: number; frames: number; start?: number; tail?: number };
