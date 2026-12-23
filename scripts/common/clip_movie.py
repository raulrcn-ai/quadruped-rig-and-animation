"""Movie and pose sheet of a clip from the PNG folders of render_action.py (needs ffmpeg and Pillow).
    python clip_movie.py movie <fps> <loops> <out.mp4> <side dir> <three-quarter dir>
    python clip_movie.py sheet <out.jpg> <side dir> <reference video> <x0,y0,x1,y1 crop> <frame,frame,...> [<label,label,...>]
The reference video is read by frame number, 1 = first."""
import os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont
if sys.argv[1] == "movie":
    fps, loops, out, side, tq = sys.argv[2:7]; n = len([f for f in os.listdir(side) if f.endswith(".png")])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", fps, "-start_number", "1", "-i", os.path.join(side, "f%04d.png"), "-framerate", fps, "-start_number", "1", "-i", os.path.join(tq, "f%04d.png"),
                    "-filter_complex", "[0][1]vstack,loop=%d:%d:0,format=yuv420p" % (int(loops) - 1, n), "-c:v", "libx264", "-crf", "17", "-r", fps, out], check=True)
    print(out, n, "frames x", loops)
else:
    out, side, video, crop, frames = sys.argv[2:7]; frames = [int(f) for f in frames.split(",")]; lab = sys.argv[7].split(",") if len(sys.argv) > 7 else [""] * len(frames); t = tempfile.mkdtemp(); f = ImageFont.load_default(22)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, os.path.join(t, "%03d.png")], check=True); box = [int(v) for v in crop.split(",")]; W = 560; cells = []
    for k, l in zip(frames, lab):
        a = Image.open(os.path.join(t, "%03d.png" % k)).convert("RGB").crop(box); a = a.resize((W, W * a.height // a.width)); b = Image.open(os.path.join(side, "f%04d.png" % k)).convert("RGB"); k0 = min(b.width, b.height * a.width / a.height) / 2; b = b.crop((int(b.width / 2 - k0), 0, int(b.width / 2 + k0), b.height)); b = b.resize((W, W * b.height // b.width))
        c = Image.new("RGB", (2 * W, max(a.height, b.height) + 30), (25, 25, 25)); c.paste(a, (0, 30)); c.paste(b, (W, 30)); ImageDraw.Draw(c).text((8, 3), "f%d  %s" % (k, l), font=f, fill=(255, 255, 255)); cells.append(c)
    col = 2; h = max(c.height for c in cells); S = Image.new("RGB", (col * 2 * W + 10, -(-len(cells) // col) * (h + 6)), (0, 0, 0)); [S.paste(c, (i % col * (2 * W + 10), i // col * (h + 6))) for i, c in enumerate(cells)]; S.save(out, quality=88); print(out, S.size)
