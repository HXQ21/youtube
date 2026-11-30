"""Sound for one episode format, driven ONLY by timeline.json (no second hand-written schedule).

  python scripts/audio/mix.py <timeline.json> <voice.wav | -> <out_dir> [--force]

Writes stems (voice.wav, music.wav, sfx.wav), mix.wav (stereo, 48 kHz, exactly the video length) and mix_report.json.
Targets: about -14 LUFS integrated (Shorts loudness, decided 2026-11-24; was -15), true peak <= -1 dBTP, measured on the written file with ffmpeg.
Music is a simple synthesized bed (plucked waltz figure + soft pad); it is NOT period music and is never presented as such.
A music file with clear rights can replace it (timeline music.file). SFX only fire on events declared in the storyboard.
Each event's sound, in this order (2026-11-29 spec T06; Bookshelf 7:00-7:21: every effect is a real recording placed on
the frame it happens):
  1. the event's own `file` (a recorded sound with clear rights, any format ffmpeg reads);
  2. a real CC0 recording in public/assets/sfx/: <name>.wav, or variants <name>_01.wav, <name>_02.wav... (one picked per
     event with rng(1000 + i), so a repeated sound is not the same take every time); public/assets/sfx/CATALOG.json says
     whether a name is a one-shot or a loop, its default gain, licence and source;
  3. only when there is no recording: the synthesized fallback of that name, with a warning.
A loop (or a recording shorter than durSec) is repeated with 0.15 s crossfades; a recording longer than durSec is cut
with a 0.12 s fade-out. lowpassHz (+ lowpassAtSec) muffles a sound from that point on (a sizzle under a lid).
Each sound starts on the first sample of its frame (frame / fps), so a contact sound and the contact picture are 0
frames apart. mix_report.json says for every event where its sound came from ("file: public/assets/sfx/..." or "synth").
Music under the voice: music.underVoiceDb (e.g. -20) sets how far below the voice (RMS while she speaks) the ducked music
sits; null falls back to a fixed duck of music.duckDb. A fingerprint of the inputs is stored so an unchanged run is
skipped (use --force).
"""
import hashlib, json, os, subprocess, sys, wave
sys.stdout.reconfigure(encoding="utf-8", errors="replace"); sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to cp1252
import numpy as np
from scipy import signal

TARGET_LUFS = -14.0   # integrated loudness of the final mix (VISUAL_DENSITY.md section 6)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repo-tool/my-video
# real CC0 recordings (T06); CATALOG.json describes them. FOOD_SFX_DIR overrides it (tests use a copy of the folder)
SFX_DIR = os.environ.get("FOOD_SFX_DIR") or os.path.join(ROOT, "public", "assets", "sfx")

SR = 48000

def db(x): return 10 ** (x / 20)
def read_wav(path):
    with wave.open(path, "rb") as w:
        assert w.getsampwidth() == 2, "voice must be 16-bit PCM"
        a = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768
        if w.getnchannels() > 1: a = a.reshape(-1, w.getnchannels()).mean(axis=1)
        if w.getframerate() != SR: a = signal.resample_poly(a, SR, w.getframerate()).astype(np.float32)
        return a
def write_wav(path, x):
    x = np.clip(x, -1, 1)
    if x.ndim == 1: x = np.stack([x, x], axis=1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())
def rng(seed): return np.random.default_rng(seed)
def env(n, a=0.005, r=0.2):
    e = np.ones(n, np.float32); na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr) ** 2; return e
def bp(x, lo, hi): return signal.sosfilt(signal.butter(2, [lo, hi], "bandpass", fs=SR, output="sos"), x).astype(np.float32)
def lp(x, f): return signal.sosfilt(signal.butter(2, f, "lowpass", fs=SR, output="sos"), x).astype(np.float32)
def hp(x, f): return signal.sosfilt(signal.butter(2, f, "highpass", fs=SR, output="sos"), x).astype(np.float32)

# ---------------------------------------------------------------- sound effects (mono, peak ~1)
def sfx_crunch(r, dur=0.55):          # flaky crust: a burst of tiny bright crackles
    n = int(dur * SR); x = np.zeros(n, np.float32)
    for _ in range(46):
        p = int(r.random() ** 1.6 * (n - 900)); m = int(r.uniform(60, 700)); x[p:p + m] += r.standard_normal(m).astype(np.float32) * np.exp(-np.arange(m) / (m / 4)) * r.uniform(0.3, 1)
    return hp(x, 1800) * env(n, 0.001, 0.15)
def sfx_thump(r, dur=0.3):            # dough folded onto the bench / a dull knock
    t = np.arange(int(dur * SR)) / SR
    return (np.sin(2 * np.pi * (95 * np.exp(-t * 9) + 45) * t) * np.exp(-t * 16) + 0.25 * lp(r.standard_normal(len(t)).astype(np.float32), 500) * np.exp(-t * 40)).astype(np.float32)
def sfx_roll(r, dur=1.1):             # rolling pin: low rumble swelling and fading
    n = int(dur * SR); t = np.arange(n) / SR
    return bp(r.standard_normal(n).astype(np.float32), 90, 420) * (np.sin(np.pi * t / dur) ** 1.5).astype(np.float32) * 2.2
def sfx_knife(r, dur=0.22):
    n = int(dur * SR); t = np.arange(n) / SR
    return (hp(r.standard_normal(n).astype(np.float32), 3500) * np.exp(-t * 28) * 0.8 + np.sin(2 * np.pi * 180 * t) * np.exp(-t * 45) * 0.7).astype(np.float32)
def sfx_bell(r, dur=1.4):             # shop door bell: inharmonic partials
    t = np.arange(int(dur * SR)) / SR; x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in [(1850, 1, 4), (2760, 0.6, 5), (4130, 0.35, 7), (5540, 0.2, 9)])
    return (x / 2).astype(np.float32)
def sfx_page(r, dur=0.5):
    n = int(dur * SR); t = np.arange(n) / SR
    return bp(r.standard_normal(n).astype(np.float32), 1200, 7000) * (np.sin(np.pi * t / dur) ** 3).astype(np.float32) * 1.3
def sfx_whoosh(r, dur=0.4):            # whip transition: a quick filtered-noise sweep
    n = int(dur * SR); t = np.arange(n) / SR; x = r.standard_normal(n).astype(np.float32)
    a, b = bp(x, 300, 1500), bp(x, 1500, 6000); k = t / dur
    return ((a * (1 - k) + b * k) * np.sin(np.pi * k) ** 2).astype(np.float32) * 1.4
def sfx_steam(r, dur=1.6):
    n = int(dur * SR); t = np.arange(n) / SR
    return hp(r.standard_normal(n).astype(np.float32), 4000) * (np.minimum(1, t / 0.15) * np.exp(-t * 2.2)).astype(np.float32) * 0.9
def sfx_sizzle(r, dur=2.6):           # batter or meat hitting hot oil: a loud hiss burst, then a steady fry with crackles
    n = int(dur * SR); t = np.arange(n) / SR
    hiss = bp(r.standard_normal(n).astype(np.float32), 2500, 11000)
    body = (0.35 + 0.65 * np.exp(-t * 5.5)) * (0.8 + 0.2 * np.sin(2 * np.pi * 7.3 * t + r.random() * 6))
    x = hiss * body.astype(np.float32)
    for _ in range(int(dur * 70)):
        p = int(r.random() ** 0.8 * (n - 600)); m = int(r.uniform(40, 420))
        x[p:p + m] += hp(r.standard_normal(m).astype(np.float32), 3000) * np.exp(-np.arange(m) / (m / 3)) * r.uniform(0.4, 1.6) * (1.4 if p < 0.25 * SR else 1.0)
    return x * env(n, 0.003, 0.5)
def sfx_pour(r, dur=0.9):             # thick batter or sauce poured from a ladle: a soft low gurgle
    n = int(dur * SR); t = np.arange(n) / SR
    x = bp(r.standard_normal(n).astype(np.float32), 180, 1400) * (0.6 + 0.4 * np.sin(2 * np.pi * 11 * t + r.random() * 6) ** 2).astype(np.float32)
    return x * (np.sin(np.pi * np.minimum(1, t / dur)) ** 0.7).astype(np.float32) * 1.6
def load_sound(path):
    """a recorded sound with clear rights -> mono float32 at SR (ffmpeg reads any format)"""
    full = path if os.path.isabs(path) else os.path.join(ROOT, path)
    if not os.path.exists(full): sys.exit(f"LỖI: không có file tiếng {path} (đường dẫn tính từ repo-tool/my-video)")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", full, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype="<f4").astype(np.float32)
def loop_fire(r, dur):                # oven fire: soft roar + random crackles
    n = int(dur * SR); x = lp(r.standard_normal(n).astype(np.float32), 420) * 1.6
    for _ in range(int(dur * 9)):
        p = int(r.random() * (n - 400)); m = int(r.uniform(40, 300)); x[p:p + m] += hp(r.standard_normal(m).astype(np.float32), 1500) * np.exp(-np.arange(m) / (m / 3)) * r.uniform(0.4, 1.2)
    return x * env(n, 0.4, 0.8) * 0.5
def loop_street(r, dur):              # town street: filtered murmur with slow swells and a few distant steps
    n = int(dur * SR); t = np.arange(n) / SR
    x = bp(r.standard_normal(n).astype(np.float32), 250, 1800) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * t + r.random() * 6)).astype(np.float32)
    for _ in range(int(dur * 2.2)):
        p = int(r.random() * (n - 3000)); m = 2400; tt = np.arange(m) / SR; x[p:p + m] += (np.sin(2 * np.pi * r.uniform(110, 170) * tt) * np.exp(-tt * 60)).astype(np.float32) * 2.0
    return x * env(n, 0.6, 1.0) * 0.5
def loop_night(r, dur):               # night: low wind + sparse crickets
    n = int(dur * SR); t = np.arange(n) / SR
    x = lp(r.standard_normal(n).astype(np.float32), 300) * (1.2 + 0.6 * np.sin(2 * np.pi * 0.11 * t)).astype(np.float32)
    x += (np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 38 * t) > 0.6) * (np.sin(2 * np.pi * 0.7 * t) > 0.2) * 0.12).astype(np.float32)
    return x * env(n, 0.8, 1.2) * 0.5
def loop_conveyor(r, dur):            # factory: mains hum + belt rattle
    n = int(dur * SR); t = np.arange(n) / SR
    x = (0.5 * np.sin(2 * np.pi * 60 * t) + 0.25 * np.sin(2 * np.pi * 120 * t) + 0.12 * np.sin(2 * np.pi * 180 * t)).astype(np.float32)
    x += bp(r.standard_normal(n).astype(np.float32), 700, 2600) * (0.25 + 0.2 * (np.sin(2 * np.pi * 7 * t) > 0)).astype(np.float32)
    return x * env(n, 0.5, 0.8) * 0.5
# ---- the kitchen set (T06): synthesized FALLBACKS only, so a storyboard never stops the pipeline before the real
# recordings are in public/assets/sfx/. They are placeholders, not the sound the video should ship with.
def sfx_sizzle_hit(r, dur=1.4):       # batter / food meeting a hot pan: a sharp bright burst that settles into a fry
    n = int(dur * SR); t = np.arange(n) / SR
    x = bp(r.standard_normal(n).astype(np.float32), 2200, 12000) * (0.25 + 0.75 * np.exp(-t * 7)).astype(np.float32)
    for _ in range(int(dur * 90)):
        p = int(r.random() ** 1.6 * (n - 500)); m = int(r.uniform(30, 300))
        x[p:p + m] += hp(r.standard_normal(m).astype(np.float32), 3500) * np.exp(-np.arange(m) / (m / 3)) * r.uniform(0.5, 1.8)
    return x * env(n, 0.002, 0.4)
def sfx_sizzle_drop(r, dur=1.0):      # shrimp / meat dropped into oil: a small splash, then crackles
    n = int(dur * SR); t = np.arange(n) / SR
    x = lp(r.standard_normal(n).astype(np.float32), 1800) * np.exp(-t * 30).astype(np.float32) * 1.5
    x += bp(r.standard_normal(n).astype(np.float32), 2500, 10000) * (0.2 + 0.8 * np.exp(-t * 5)).astype(np.float32)
    return x * env(n, 0.002, 0.3)
def sfx_pour_batter(r, dur=1.2): return sfx_pour(r, dur)
def sfx_lid_clack(r, dur=0.35):       # a wooden lid set on a pan: two quick knocks, low body + rim click
    t = np.arange(int(dur * SR)) / SR; x = np.zeros(len(t), np.float32)
    for t0, g in ((0.0, 1.0), (0.045, 0.55)):
        tt = np.clip(t - t0, 0, None); on = (t >= t0).astype(np.float32)
        x += on * g * (np.sin(2 * np.pi * 210 * tt) * np.exp(-tt * 38) + 0.5 * np.sin(2 * np.pi * 860 * tt) * np.exp(-tt * 70)).astype(np.float32)
    return x + 0.15 * hp(r.standard_normal(len(t)).astype(np.float32), 2500) * np.exp(-t * 90).astype(np.float32)
def sfx_chop(r, dur=0.18):            # a knife through food into a board
    t = np.arange(int(dur * SR)) / SR
    return (np.sin(2 * np.pi * 140 * t) * np.exp(-t * 55) + 0.6 * hp(r.standard_normal(len(t)).astype(np.float32), 2000) * np.exp(-t * 80)).astype(np.float32)
def sfx_plate_set(r, dur=0.6):        # a plate set down on a table: a dull knock and a short ceramic ring
    t = np.arange(int(dur * SR)) / SR
    ring = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in [(2350, 0.5, 14), (3710, 0.3, 18), (5180, 0.15, 24)])
    return (np.sin(2 * np.pi * 120 * t) * np.exp(-t * 40) + ring).astype(np.float32)
def sfx_crisp_bite(r, dur=0.4): return sfx_crunch(r, dur)
def loop_sizzle(r, dur):              # a pan frying steadily
    return sfx_sizzle(r, dur) * 0.8
def loop_oil_heat(r, dur):            # oil heating: a faint hiss and sparse ticks
    n = int(dur * SR); x = hp(r.standard_normal(n).astype(np.float32), 5000) * 0.25
    for _ in range(int(dur * 6)):
        p = int(r.random() * (n - 300)); m = int(r.uniform(30, 200)); x[p:p + m] += hp(r.standard_normal(m).astype(np.float32), 3000) * np.exp(-np.arange(m) / (m / 3)) * r.uniform(0.4, 1.0)
    return x * env(n, 0.3, 0.5)
def loop_simmer(r, dur):              # broth simmering: soft low bubbles
    n = int(dur * SR); x = lp(r.standard_normal(n).astype(np.float32), 250) * 0.4
    for _ in range(int(dur * 14)):
        p = int(r.random() * (n - 2000)); m = int(r.uniform(400, 1600)); tt = np.arange(m) / SR
        x[p:p + m] += (np.sin(2 * np.pi * r.uniform(180, 420) * tt * (1 + tt * 6)) * np.exp(-tt * 30)).astype(np.float32) * r.uniform(0.3, 0.8)
    return x * env(n, 0.4, 0.6)
def loop_kitchen_room(r, dur):        # a quiet kitchen: room tone and the odd distant clink
    n = int(dur * SR); x = lp(r.standard_normal(n).astype(np.float32), 600) * 0.6
    for _ in range(int(dur * 0.8)):
        p = int(r.random() * (n - 6000)); y = sfx_plate_set(r, 0.12) * 0.15; x[p:p + len(y)] += y
    return x * env(n, 0.6, 0.8)
ONE = {"crunch": sfx_crunch, "thump": sfx_thump, "roll": sfx_roll, "knife": sfx_knife, "bell": sfx_bell, "page": sfx_page, "steam": sfx_steam, "whoosh": sfx_whoosh,
       "sizzle": sfx_sizzle, "pour": sfx_pour,
       "sizzle_hit": sfx_sizzle_hit, "sizzle_drop": sfx_sizzle_drop, "pour_batter": sfx_pour_batter, "lid_clack": sfx_lid_clack, "chop": sfx_chop,
       "plate_set": sfx_plate_set, "crisp_bite": sfx_crisp_bite}
LOOP = {"fire": loop_fire, "street": loop_street, "night": loop_night, "conveyor": loop_conveyor,
        "sizzle_loop": loop_sizzle, "oil_heat": loop_oil_heat, "simmer": loop_simmer, "kitchen_room": loop_kitchen_room}
GAIN = {"sizzle": -1, "pour": -6, "crunch": 0, "thump": -2, "roll": -6, "knife": -4, "bell": -9, "page": -7, "steam": -8, "whoosh": -9, "fire": -9, "street": -11, "night": -10, "conveyor": -12,
        "sizzle_hit": 0, "sizzle_drop": -2, "pour_batter": -6, "lid_clack": -2, "chop": -3, "plate_set": -5, "crisp_bite": -1,
        "sizzle_loop": -5, "oil_heat": -9, "simmer": -9, "kitchen_room": -13}


def catalog():
    """public/assets/sfx/CATALOG.json: {"sounds": {name: {"kind": "one" | "loop", "gainDb": n, "license": "CC0", ...}}}"""
    f = os.path.join(SFX_DIR, "CATALOG.json")
    return json.load(open(f, encoding="utf-8")).get("sounds", {}) if os.path.exists(f) else {}


def recordings(name):
    """the real recordings of a sound name in public/assets/sfx/: <name>.wav and/or <name>_NN.wav, sorted"""
    if not os.path.isdir(SFX_DIR):
        return []
    import re
    pat = re.compile("^" + re.escape(name) + r"(_\d+)?\.wav$", re.I)
    return sorted(os.path.join(SFX_DIR, f) for f in os.listdir(SFX_DIR) if pat.match(f))


def fit_length(x, dur, loop):
    """a recording to the event's length: repeated with 0.15 s crossfades when it is a loop or too short, cut with a
    0.12 s fade-out when it is longer; dur None = as recorded"""
    if not dur:
        return x
    n = int(dur * SR)
    if len(x) >= n:
        y = x[:n].copy(); f = min(n, int(0.12 * SR)); y[-f:] *= np.linspace(1, 0, f); return y
    if not loop and len(x) >= int(0.5 * n):
        return x
    xf = int(0.15 * SR)
    if len(x) <= 2 * xf:
        return np.tile(x, n // max(1, len(x)) + 1)[:n]
    out, pos = np.zeros(n + len(x), np.float32), 0
    ramp = np.linspace(0, 1, xf, dtype=np.float32)
    while pos < n:
        seg = x.copy()
        if pos:
            seg[:xf] *= ramp; out[pos:pos + xf] *= ramp[::-1]
        out[pos:pos + len(seg)] += seg; pos += len(seg) - xf
    return out[:n] * env(n, 0.08, 0.25)


def lowpass_from(x, hz, at_sec):
    """x low-passed at hz from at_sec on (a 0.1 s blend from dry to filtered)"""
    y = lp(x, hz); a = int(at_sec * SR)
    if a <= 0:
        return y
    if a >= len(x):
        return x
    k = np.zeros(len(x), np.float32); b = min(len(x), a + int(0.1 * SR)); k[a:b] = np.linspace(0, 1, b - a); k[b:] = 1
    return x * (1 - k) + y * k


def sfx_sources(tl):
    """(event index -> chosen recording or None) for every sfx event without its own file; the fingerprint uses it too"""
    out = {}
    for i, e in enumerate(tl["events"]):
        if e["type"] != "sfx" or e.get("file"):
            continue
        files = recordings(e["name"])
        out[i] = files[int(rng(1000 + i).integers(0, len(files)))] if files else None
    return out

# ---------------------------------------------------------------- music bed
def pluck(freq, dur, r):
    n = int(dur * SR); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * freq * k * t) * np.exp(-t * (3.2 + 1.3 * k)) / k ** 1.4 for k in range(1, 6))
    return (x * np.minimum(1, t / 0.004)).astype(np.float32)
def pad(freqs, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t + i) + 0.4 * np.sin(2 * np.pi * f * 2.003 * t) for i, f in enumerate(freqs))
    return (x / len(freqs) * np.sin(np.pi * np.minimum(1, t / dur)) ** 0.5).astype(np.float32)
NOTE = lambda m: 440 * 2 ** ((m - 69) / 12)
# gentle waltz progressions (MIDI roots + chord tones); the section changes with the chapter so a long film is not one loop
PROGS = [[(48, [60, 64, 67]), (45, [57, 60, 64]), (41, [57, 60, 65]), (43, [59, 62, 67])],
         [(45, [57, 60, 64]), (41, [57, 60, 65]), (48, [60, 64, 67]), (43, [59, 62, 65])],
         [(41, [57, 60, 65]), (43, [59, 62, 67]), (40, [55, 59, 64]), (45, [57, 60, 64])]]
def music(total, chapters, seed=11, bpm=92):
    n = int(total * SR); L = np.zeros(n + SR * 4, np.float32); R = np.zeros_like(L); r = rng(seed); beat = 60 / bpm; bar = 3 * beat
    starts = [c["startSec"] for c in chapters] or [0]
    t, k = 0.0, 0
    while t < total:
        sec = max(0, sum(1 for s in starts if s <= t) - 1); root, chord = PROGS[sec % len(PROGS)][k % 4]
        i = int(t * SR)
        def put(x, pan, g):
            m = min(len(x), len(L) - i); L[i:i + m] += x[:m] * g * (1 - pan); R[i:i + m] += x[:m] * g * pan
        put(pluck(NOTE(root), bar * 1.2, r), 0.45, 0.5)
        for b in (1, 2):
            j = int((t + b * beat) * SR); x = sum(pluck(NOTE(c), beat * 1.6, r) for c in chord) * 0.22
            m = min(len(x), len(L) - j); L[j:j + m] += x[:m] * 0.6; R[j:j + m] += x[:m] * 0.4
        if k % 2 == 0:  # a sparse melody note on some bars
            mel = pluck(NOTE(chord[int(r.integers(0, 3))] + 12), beat * 2.5, r) * 0.3; j = int((t + r.choice([0, 1, 1.5]) * beat) * SR); m = min(len(mel), len(L) - j); L[j:j + m] += mel[:m] * 0.35; R[j:j + m] += mel[:m] * 0.65
        p = pad([NOTE(c - 12) for c in chord], bar) * 0.1; m = min(len(p), len(L) - i); L[i:i + m] += p[:m]; R[i:i + m] += p[:m]
        t += bar; k += 1
    out = np.stack([L[:n], R[:n]], axis=1)
    fade = int(2.5 * SR); out[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 1.5; out[:int(0.4 * SR)] *= np.linspace(0, 1, int(0.4 * SR))[:, None]
    return out / (np.abs(out).max() + 1e-9)

# ---------------------------------------------------------------- loudness
def measure(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    txt = r.stderr; I = float(txt.rsplit("I:", 1)[1].split("LUFS")[0]); tp = float(txt.rsplit("Peak:", 1)[1].split("dBFS")[0])
    return I, tp

def fingerprint(tl, voice_path):
    """the mix's inputs in 16 hex digits: the timeline's own fingerprint, its sound events, music and gains, the voice
    size, and the size + mtime of every recording used, of CATALOG.json (its gains and kinds) and of the music file
    (spec v2 V07, E2: a gain changed in the catalog or a new music file used to reuse the old mix)"""
    has_voice = voice_path != "-"
    srcs = sfx_sources(tl)
    used_files = sorted({f for f in srcs.values() if f} | {(e["file"] if os.path.isabs(e["file"]) else os.path.join(ROOT, e["file"])) for e in tl["events"] if e["type"] == "sfx" and e.get("file")})
    mfile = (tl.get("music") or {}).get("file")
    if mfile:
        used_files.append(mfile if os.path.isabs(mfile) else os.path.join(ROOT, mfile))
    used_files.append(os.path.join(SFX_DIR, "CATALOG.json"))
    stamp = [[os.path.relpath(f, ROOT).replace(os.sep, "/") if f.startswith(ROOT) else os.path.basename(f), os.path.getsize(f), os.stat(f).st_mtime_ns]
             for f in used_files if os.path.exists(f)]
    return hashlib.sha256(json.dumps([tl["fingerprint"], tl["events"], tl["music"], tl["sfxGainDb"], tl["totalFrames"], os.path.getsize(voice_path) if has_voice else 0, 6, stamp],
                                     sort_keys=True).encode()).hexdigest()[:16]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]; force = "--force" in sys.argv
    if len(args) != 3: sys.exit(__doc__)
    tl_path, voice_path, out = args; tl = json.load(open(tl_path, encoding="utf8")); os.makedirs(out, exist_ok=True)
    total = tl["totalFrames"] / tl["fps"]; n = int(round(total * SR)); has_voice = voice_path != "-"
    # the recordings used, the catalog and the music file (path, size, mtime) are part of the inputs (T06, spec v2 V07)
    srcs = sfx_sources(tl)
    fp = fingerprint(tl, voice_path)
    rep_path = os.path.join(out, "mix_report.json")
    if not force and os.path.exists(rep_path) and json.load(open(rep_path, encoding="utf-8")).get("fingerprint") == fp and os.path.exists(os.path.join(out, "mix.wav")):
        print(f"mix: đầu vào không đổi (fingerprint {fp}), dùng lại {out}/mix.wav"); return
    voice = np.zeros(n, np.float32)
    if has_voice:
        v = read_wav(voice_path); m = min(n, len(v)); voice[:m] = v[:m]
        if len(v) > n + SR // 10: sys.exit(f"LỖI: giọng đọc ({len(v) / SR:.2f}s) dài hơn video ({total:.2f}s). Dựng lại timeline.")
        voice = hp(voice, 70); voice /= (np.abs(voice).max() + 1e-9); voice *= db(-3)
    # sfx
    sfx = np.zeros((n, 2), np.float32); used = []; cat = catalog(); synth_names = set()
    for i, e in enumerate(tl["events"]):
        if e["type"] != "sfx": continue
        name = e["name"]; r = rng(1000 + i); info = cat.get(name, {}); loop = info.get("kind") == "loop" or name in LOOP
        if e.get("file"):
            x = fit_length(load_sound(e["file"]), e.get("durSec"), loop); source = f"file: {e['file']}"
        elif srcs.get(i):
            x = fit_length(load_sound(srcs[i]), e.get("durSec") or (4.0 if loop else None), loop)
            source = "file: " + os.path.relpath(srcs[i], ROOT).replace(os.sep, "/")
        elif name in ONE: x = ONE[name](r, e["durSec"]) if e.get("durSec") else ONE[name](r); source = "synth"
        elif name in LOOP: x = LOOP[name](r, e["durSec"] or 4.0); source = "synth"
        else: sys.exit(f"LỖI: SFX \"{name}\" chưa được định nghĩa (có: {', '.join(list(ONE) + list(LOOP))}). Sửa storyboard, đặt public/assets/sfx/{name}.wav, hoặc dùng file tiếng thu (file).")
        if source == "synth": synth_names.add(name)
        if e.get("lowpassHz"): x = lowpass_from(x, float(e["lowpassHz"]), float(e.get("lowpassAtSec") or 0))
        x = x / (np.abs(x).max() + 1e-9) * db(info.get("gainDb", GAIN.get(name, 0)) + e.get("gainDb", 0) + tl["sfxGainDb"] + 5)
        a = int(round(e["frame"] * SR / tl["fps"])); m = min(len(x), n - a)   # first sample of the event's frame: 0 frames off the picture
        if m <= 0: continue
        pan = 0.5 + 0.18 * np.sin(i * 2.4)
        sfx[a:a + m, 0] += x[:m] * (1 - pan) * 2; sfx[a:a + m, 1] += x[:m] * pan * 2
        used.append({"name": name, "sec": round(a / SR, 4), "frame": e["frame"], "trigger": e.get("trigger", "word"), "file": e.get("file"), "source": source,
                     **({"lowpassHz": e["lowpassHz"], "lowpassAtSec": e.get("lowpassAtSec") or 0} if e.get("lowpassHz") else {})})
    for name in sorted(synth_names):
        print(f'[mix] đang dùng SFX tổng hợp cho "{name}", nên thay bằng public/assets/sfx/{name}.wav')
    # music (file or synth), ducked under the voice
    mcfg = tl["music"]
    if mcfg.get("file"):
        tmp = os.path.join(out, "_music_src.wav"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", mcfg["file"], "-t", f"{total:.3f}", "-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le", tmp], check=True)
        with wave.open(tmp, "rb") as w: mus = (np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768).reshape(-1, 2)[:n]
        mus = np.pad(mus, ((0, n - len(mus)), (0, 0))); mus /= (np.abs(mus).max() + 1e-9); music_src = f"file: {mcfg['file']}"
    else: mus = music(total, tl["chapters"]); music_src = "synthesized bed (not period music)"
    mus = np.pad(mus, ((0, max(0, n - len(mus))), (0, 0)))[:n]     # exactly the video length, whatever the rounding
    e = np.abs(voice); win = int(0.05 * SR); e = np.convolve(e, np.ones(win) / win, mode="same")
    att, rel = np.exp(-1 / (0.06 * SR)), np.exp(-1 / (0.45 * SR)); g = np.empty(n, np.float32); s = 0.0
    th = db(-38)
    dec = 240; ed = e[::dec]; gd = np.empty(len(ed), np.float32)        # envelope follower at 200 Hz, then interpolated
    a2, r2 = att ** dec, rel ** dec
    for i, x in enumerate(ed):
        tgt = 1.0 if x > th else 0.0; s = a2 * s + (1 - a2) * tgt if tgt > s else r2 * s + (1 - r2) * tgt; gd[i] = s
    g = np.interp(np.arange(n), np.arange(len(ed)) * dec, gd).astype(np.float32)
    mus = mus * db(mcfg["gainDb"] + 12)
    rms = lambda x, m: float(np.sqrt(np.mean(np.square(x[m])) + 1e-12))
    speech = g > 0.5
    duck_db = mcfg["duckDb"]
    if mcfg.get("underVoiceDb") is not None and has_voice and speech.sum() > SR // 2:
        # deep enough that the music sits underVoiceDb below the voice while she speaks (never louder than undocked)
        gap = 20 * np.log10(rms(mus.mean(axis=1), speech) / rms(voice, speech))
        duck_db = float(min(0.0, max(-40.0, mcfg["underVoiceDb"] - gap)))
    duck = db(duck_db) ** g
    mus = mus * duck[:, None]
    under = round(20 * np.log10(rms(mus.mean(axis=1), speech) / rms(voice, speech)), 1) if has_voice and speech.sum() > SR // 2 else None
    mix = np.stack([voice, voice], axis=1) + mus + sfx
    write_wav(os.path.join(out, "voice.wav"), voice); write_wav(os.path.join(out, "music.wav"), mus); write_wav(os.path.join(out, "sfx.wav"), sfx)
    raw = os.path.join(out, "_mix_raw.wav"); mix /= max(1.0, np.abs(mix).max() / 0.98); write_wav(raw, mix)
    # normalise to TARGET_LUFS with a true-peak ceiling: static gain first, limiter only if the peak would exceed -1 dBTP
    # A soft limiter first tames isolated SFX peaks, then a static gain lands on TARGET_LUFS; the gain is lowered if the
    # measured true peak would pass -1 dBTP (keeps the voice natural: no dynamic loudness riding).
    final = os.path.join(out, "mix.wav"); lim = os.path.join(out, "_mix_lim.wav")
    for limit in (0.7, 0.5, 0.36, 0.26, 0.18):   # the gentlest limiter that still lets the static gain reach TARGET_LUFS under the ceiling
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", f"alimiter=limit={limit}:attack=2:release=80:level=disabled", "-ar", str(SR), "-c:a", "pcm_s16le", lim], check=True)
        I, tp = measure(lim)
        if TARGET_LUFS - I <= -1.3 - tp: break
    gain = min(TARGET_LUFS - I, -1.3 - tp)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", lim, "-af", f"volume={gain:.2f}dB", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", final], check=True)
    I2, tp2 = measure(final); os.remove(raw); os.remove(lim)
    with wave.open(final, "rb") as w: dur = w.getnframes() / SR
    rep = {"fingerprint": fp, "durationSec": round(dur, 3), "videoSec": round(total, 3), "sampleRate": SR, "channels": 2, "integratedLUFS": I2, "truePeakDb": tp2, "targetLUFS": TARGET_LUFS, "ceilingDbTP": -1,
           "hasVoice": has_voice, "music": music_src, "musicGainDb": mcfg["gainDb"], "duckDb": round(duck_db, 1), "underVoiceTargetDb": mcfg.get("underVoiceDb"), "musicUnderVoiceDb": under, "sfxCount": len(used), "sfxSynth": sorted(synth_names), "sfx": used, "stems": ["voice.wav", "music.wav", "sfx.wav"]}
    json.dump(rep, open(rep_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    ok = abs(I2 - TARGET_LUFS) <= 1.0 and tp2 <= -1.0 and abs(dur - total) < 0.05
    print(f"mix.wav: {dur:.2f}s (video {total:.2f}s), {I2:.1f} LUFS, true peak {tp2:.1f} dBTP, {len(used)} SFX, nhạc: {music_src}"
          + (f", nhạc dưới giọng {under} dB (duck {duck_db:.1f} dB)" if under is not None else "") + ("" if has_voice else "  [KHÔNG CÓ GIỌNG ĐỌC: bản nháp]"))
    if not ok: print(f"CẢNH BÁO: chưa đạt mục tiêu {TARGET_LUFS:.0f} LUFS (+-1), true peak <= -1 dBTP, hoặc độ dài lệch video."); sys.exit(2)

if __name__ == "__main__":      # importable (tests call fingerprint())
    main()
