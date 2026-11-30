"""Boards for the spec v2.1 checks (system Python with PIL; Blender's own Python has none):
  python tests/blender/make_boards.py turnaround <dir>   -> <dir>/roundrick_turnaround_360.jpg + qa_zoom_rig.jpg
  python tests/blender/make_boards.py scene <video.mp4> <out.jpg> <spec.json>
      spec = [{"name": ..., "frame": n, "box": [x, y] (top-left, share of the frame), "size": px}]: 300 % zoom crops of
      the final video (QA mốc 2, spec v2.1 hạng mục 3)
Labels use a TrueType font with Vietnamese marks (Arial / Segoe UI / DejaVu Sans), never PIL's ASCII default."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

FONTS = ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]


def font(size):
    for f in FONTS:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def turnaround(d):
    rep = json.load(open(os.path.join(d, "turnaround_360.json"), encoding="utf-8"))
    f = font(30)
    ims = [Image.open(p).convert("RGB").resize((432, 768)) for p in rep["stills"]]
    board = Image.new("RGB", (432 * len(ims), 768 + 50), "white")
    dr = ImageDraw.Draw(board)
    for k, (im, r) in enumerate(zip(ims, rep["views"])):
        board.paste(im, (432 * k, 50))
        dr.text((432 * k + 10, 8), f"{r['deg']}°  view_yaw {r['view_yaw']:+.0f}°", fill="black", font=f)
    board.save(os.path.join(d, "roundrick_turnaround_360.jpg"), quality=90)
    tiles = []
    for z in rep["zooms"]:
        im = Image.open(z["path"]).convert("RGB")
        W, H = im.size
        x0, y0 = int(z["crop"][0] * W), int(z["crop"][1] * H)
        c = im.crop((x0, y0, x0 + 300, y0 + 300)).resize((900, 900), Image.NEAREST)
        t = Image.new("RGB", (900, 950), "white")
        t.paste(c, (0, 50))
        ImageDraw.Draw(t).text((10, 8), z["name"] + " (300 %)", fill="black", font=f)
        tiles.append(t)
    zb = Image.new("RGB", (1800, 1900), "white")
    for k, t in enumerate(tiles):
        zb.paste(t, ((k % 2) * 900, (k // 2) * 950))
    zb.save(os.path.join(d, "qa_zoom_rig.jpg"), quality=90)
    print("boards ->", d)


def scene(video, out, spec_path):
    import subprocess
    spec = json.load(open(spec_path, encoding="utf-8"))
    f = font(30)
    tiles = []
    for z in spec:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", "select=eq(n\\," + str(z["frame"]) + ")","-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True).stdout
        im = Image.frombytes("RGB", (1080, 1920), raw)
        size = int(z.get("size", 300))
        x0, y0 = int(z["box"][0] * 1080), int(z["box"][1] * 1920)
        c = im.crop((x0, y0, x0 + size, y0 + size)).resize((900, 900), Image.NEAREST)
        t = Image.new("RGB", (900, 950), "white")
        t.paste(c, (0, 50))
        ImageDraw.Draw(t).text((10, 8), f"{z['name']} (khung {z['frame']}, {round(900 / size * 100)} %)", fill="black", font=f)
        tiles.append(t)
    cols = 2
    rows = (len(tiles) + 1) // 2
    zb = Image.new("RGB", (900 * cols, 950 * rows), "white")
    for k, t in enumerate(tiles):
        zb.paste(t, ((k % cols) * 900, (k // cols) * 950))
    zb.save(out, quality=90)
    print("board ->", out)


if __name__ == "__main__":
    if sys.argv[1] == "scene":
        scene(*sys.argv[2:5])
    else:
        {"turnaround": turnaround}[sys.argv[1]](sys.argv[2])
