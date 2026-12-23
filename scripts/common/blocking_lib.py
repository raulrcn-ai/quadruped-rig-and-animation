"""Shared functions for blocking and polish: the arithmetic every animation needs, the same in Houdini and Blender.

Nothing here calls the program. What depends on it (evaluate the rig, render, write keys) is in scripts/<program>/; the
table of who does what is in references/method/blocking.md, "Shared functions".

    import sys; sys.path.insert(0, "<path-to-skill>/scripts/common")
    import blocking_lib as L

Camera   project(points, cam)                world points -> pixels of the rig's camera
         fit_map(rig_px, video_px)           pixels of the rig's camera -> pixels of the video (scale and offset per axis)
Marks    grid_crop(image, marks, box, out)   zoomed crop with a px grid and the marks drawn on it (needs Pillow)
Time     slow_factor_fall(g), slow_factor_stride(real_hz, video_hz)   how many times slower than real the video plays
         retime(frames, slow_factor)         frames at real speed (divides; see the function)
         gait(frames, fps, stride, hip)      frequency, speed and Froude number of a cycle
Pose     solve(evaluate, start, target)      control values that put a point (or angles) on the target, rig as a black box
         stance_target(touch, speed, ...)    where a planted paw must be on each frame of a treadmill cycle
         reach(bend, upper, lower), bend_at(ratio, upper, lower)       joint angle <-> root-to-tip distance / leg length
Tail     drive(frames, values, period)       phase and size of the bounce or sway of the tail root in a cycle
         tail_wave(n, frame, period, ...)    angle of each tail segment: the root pulls, the rest follows late
Curve    slopes(frames, values, period), curve(frames, values, t, ...) cubic that does not overshoot its keys, cyclic or not

Frames are frames, distances are in the scene's unit (metres), angles in degrees. Run with no arguments: self-test.
"""
import math

import numpy as np


# ---------------------------------------------------------------- camera
def project(points, cam):
    """cam: {"world": 4x4 with the axes and position in ROWS (Houdini; in Blender transpose matrix_world), "focal",
    "aperture" (horizontal, same unit as focal), "resx", "resy"}. The camera looks down its own -Z, +Y up.
    Returns (N, 2) pixels, origin at the top left. A point behind the camera comes out as nan."""
    p = np.atleast_2d(np.asarray(points, float))
    local = np.c_[p, np.ones(len(p))] @ np.linalg.inv(np.asarray(cam["world"], float))
    depth = np.where(local[:, 2] < 0, -local[:, 2], np.nan)
    k = cam["focal"] / cam["aperture"] * cam["resx"]
    return np.c_[cam["resx"] / 2 + k * local[:, 0] / depth, cam["resy"] / 2 - k * local[:, 1] / depth]


def fit_map(rig_px, video_px):
    """Least-squares scale and offset per axis between the same points in the two images: video = rig * scale + offset.
    Returns (scale, offset, worst error in px). The generator may stretch the two axes differently."""
    a, b = np.asarray(rig_px, float), np.asarray(video_px, float)
    scale, offset = np.zeros(2), np.zeros(2)
    for i in range(2):
        scale[i], offset[i] = np.linalg.lstsq(np.c_[a[:, i], np.ones(len(a))], b[:, i], rcond=None)[0]
    return scale, offset, float(np.abs(a * scale + offset - b).max())


# ---------------------------------------------------------------- marks
CERTAINTY = {"high": (0, 230, 0), "medium": (255, 150, 0), "low": (255, 0, 0)}


def grid_crop(image, marks, box, out, zoom=3, chains=(), step=10, label=50):
    """marks: {point: [u, v, "high" | "medium" | "low"]}, in pixels of the whole image (keypose_marks.json, one frame).
    box: (x0, y0, x1, y1). chains: lists of point names joined by a line. A grid line every `step` px, numbered every
    `label` px, so a mark is read and corrected in pixels of the original image."""
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = [int(v) for v in box]
    img = Image.open(image).convert("RGB").crop((x0, y0, x1, y1))
    img = img.resize(((x1 - x0) * zoom, (y1 - y0) * zoom), Image.NEAREST)
    d = ImageDraw.Draw(img)
    for x in range(-(-x0 // step) * step, x1, step):
        d.line([((x - x0) * zoom, 0), ((x - x0) * zoom, img.size[1])], fill=(40, 40, 40) if x % label == 0 else (95, 95, 95))
        if x % label == 0:
            d.text(((x - x0) * zoom + 2, 2), str(x), fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    for y in range(-(-y0 // step) * step, y1, step):
        d.line([(0, (y - y0) * zoom), (img.size[0], (y - y0) * zoom)], fill=(40, 40, 40) if y % label == 0 else (95, 95, 95))
        if y % label == 0:
            d.text((2, (y - y0) * zoom + 2), str(y), fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    place = {n: ((m[0] - x0) * zoom, (m[1] - y0) * zoom, m[2]) for n, m in marks.items() if m}
    for chain in chains:
        line = [place[n][:2] for n in chain if n in place]
        if len(line) > 1:
            d.line(line, fill=(255, 255, 255), width=2)
    for n, (x, y, c) in place.items():
        d.ellipse([x - 5, y - 5, x + 5, y + 5], outline=CERTAINTY[c], width=3)
        d.text((x + 7, y - 6), n, fill=CERTAINTY[c])
    img.save(out)


# ---------------------------------------------------------------- time
def slow_factor_fall(measured_g, real_g=9.81):
    """How many times slower than real the video plays, from the gravity measured on a flight or a fall."""
    return math.sqrt(real_g / measured_g)


def slow_factor_stride(real_hz, video_hz):
    """The same, from the stride frequency: real animal in the SAME gait ÷ the video's paws."""
    return real_hz / video_hz


def retime(frames, slow_factor, first=None):
    """Frames at real speed. The distance of each frame to the first one is DIVIDED by the slow factor: a video 2 times
    slower than real (slow_factor 2) with 100 frames becomes 50 frames, and plays faster. A factor below 1 (the video is
    faster than real) makes it longer."""
    if slow_factor <= 0:
        raise ValueError("slow_factor must be positive: real speed ÷ speed of the video")
    first = frames[0] if first is None else first
    return [first + (f - first) / slow_factor for f in frames]


def gait(cycle_frames, fps, stride, hip_height):
    """stride: how far the body advances in one cycle (treadmill: speed x duration). Froude = v² / (g · hip height)."""
    hz = fps / cycle_frames
    speed = stride * hz
    return {"hz": hz, "speed": speed, "froude": speed ** 2 / (9.81 * hip_height)}


# ---------------------------------------------------------------- pose
def reach(bend, upper, lower):
    """Distance root -> tip ÷ (upper + lower) for a joint angle of `bend` degrees (180 = straight)."""
    return math.sqrt(upper ** 2 + lower ** 2 - 2 * upper * lower * math.cos(math.radians(bend))) / (upper + lower)


def bend_at(ratio, upper, lower):
    """Joint angle (180 = straight) for a given distance root -> tip ÷ (upper + lower)."""
    d = ratio * (upper + lower)
    return math.degrees(math.acos(max(-1.0, min(1.0, (upper ** 2 + lower ** 2 - d ** 2) / (2 * upper * lower)))))


def stance_target(touch, speed, frame, touch_frame, forward=(0.0, 0.0, 1.0)):
    """Where the contact point must be on `frame` of an in-place cycle: the touch position minus the treadmill travel.
    speed: metres per frame. Clip that travels: speed 0 (the paw stays where it touched)."""
    return np.asarray(touch, float) - np.asarray(forward, float) * speed * (frame - touch_frame)


def drive(frames, values, period, harmonics=(1, 2)):
    """The strongest harmonic of a periodic track (key frames, not evenly spaced): (harmonic, phase, amplitude), where the
    track is amplitude * cos(harmonic * w - phase), w = 2 pi (frame - 1) / period."""
    w = 2 * np.pi * (np.asarray(frames, float) - 1) / period
    A = np.stack([np.ones_like(w)] + [g(h * w) for h in (1, 2) for g in (np.cos, np.sin)], 1)
    c = np.linalg.lstsq(A, np.asarray(values, float), rcond=None)[0]
    best = max(harmonics, key=lambda h: math.hypot(c[2 * h - 1], c[2 * h]))
    return best, math.atan2(c[2 * best], c[2 * best - 1]), math.hypot(c[2 * best - 1], c[2 * best])


def tail_wave(n, frame, period, root, deg, lag=math.pi / 2):
    """Angle of each of the n tail segments (degrees, against its carriage), base to tip, along one axis.
    root: drive() of the tail root on that axis. deg: (base, tip) amplitude. The base leans against the speed of the root
    (the root goes up, the tail hangs back down); each segment repeats it later, `lag` radians in all at the tip, where it
    is opposite to the root: the tip stays while the root moves. Whole-segment angles: a channel gets the difference
    between a segment and the one before."""
    h, ph, _ = root; w = 2 * math.pi * (frame - 1) / period
    u = [i / max(n - 1, 1) for i in range(n)]
    return [(deg[0] + (deg[1] - deg[0]) * x) * math.sin(h * w - ph - lag * x) for x in u]


def solve(evaluate, start, target, limits=None, tol=1e-5, steps=40, probe=0.05, damping=1e-3, weights=None):
    """Values of a few channels that take `evaluate(values) -> measured` to `target` (a position, angles, or both in one
    list), with the rig as a black box: evaluate() sets the channels on the program's test bench and reads the result.
    Damped least squares (Levenberg-Marquardt) with a numeric derivative of `probe` in each channel's unit.
    limits: [(min, max)] per channel. weights: per measured number, when units are mixed (metres and degrees).
    Returns (values, remaining error, reached). reached False = the rig does not get there inside the limits: read
    references/method/blocking-special-cases.md, "A planted paw in the air", before forcing anything."""
    x, target = np.asarray(start, float).copy(), np.asarray(target, float).ravel()
    w = np.ones(len(target)) if weights is None else np.asarray(weights, float)
    low, high = (np.full(len(x), -np.inf), np.full(len(x), np.inf)) if limits is None else np.asarray(limits, float).T
    x = np.clip(x, low, high)

    def error(v):
        return (np.asarray(evaluate(list(v)), float).ravel() - target) * w

    e = error(x)
    for _ in range(steps):
        if np.linalg.norm(e) <= tol:
            break
        jac = np.zeros((len(e), len(x)))
        for i in range(len(x)):
            h = probe if x[i] + probe <= high[i] else -probe
            moved = x.copy(); moved[i] += h
            jac[:, i] = (error(moved) - e) / h
        normal = jac.T @ jac
        size = float(np.trace(normal)) / len(x) or 1.0
        for _ in range(8):
            new = np.clip(x - np.linalg.solve(normal + damping * size * np.eye(len(x)), jac.T @ e), low, high)
            e_new = error(new)
            if np.linalg.norm(e_new) < np.linalg.norm(e):
                x, e, damping = new, e_new, max(damping / 5, 1e-9)
                break
            damping *= 5
        else:
            break
    left = float(np.linalg.norm(e))
    return [float(v) for v in x], left, left <= tol


# ---------------------------------------------------------------- curve
def slopes(frames, values, period=None):
    """Slope per frame at each key of a cubic that does not pass the values of its keys (monotone, Fritsch-Butland
    weights for uneven spacing). period: length of the cycle in frames; do not repeat the first key at the end."""
    t, v, n = [float(f) for f in frames], [float(x) for x in values], len(frames)
    if n == 1:
        return [0.0]

    def inner(h0, h1, d0, d1):
        if d0 * d1 <= 0:
            return 0.0
        a, b = 2 * h1 + h0, h1 + 2 * h0
        return (a + b) / (a / d0 + b / d1)

    if period:
        h = [(t[(i + 1) % n] - t[i]) % period for i in range(n)]
        d = [(v[(i + 1) % n] - v[i]) / h[i] for i in range(n)]
        return [inner(h[i - 1], h[i], d[i - 1], d[i]) for i in range(n)]
    h = [t[i + 1] - t[i] for i in range(n - 1)]
    d = [(v[i + 1] - v[i]) / h[i] for i in range(n - 1)]
    return [d[0]] + [inner(h[i - 1], h[i], d[i - 1], d[i]) for i in range(1, n - 1)] + [d[-1]]


def curve(frames, values, t, slope_in=None, slope_out=None, period=None):
    """Value at frame t of the cubic (Hermite) through the keys. slope_in / slope_out: slopes per frame on each side of
    every key, when they differ (touch, lift-off, solved stance); default: slopes()."""
    n = len(frames)
    base = slopes(frames, values, period) if slope_in is None or slope_out is None else None
    si, so = slope_in or base, slope_out or base
    if n == 1:
        return float(values[0])
    if period:
        t = frames[0] + (t - frames[0]) % period
        i = max(k for k in range(n) if frames[k] <= t)
        j = (i + 1) % n
        end = frames[j] if j else frames[0] + period
    else:
        t = min(max(t, frames[0]), frames[-1])
        i = min(n - 2, max(k for k in range(n) if frames[k] <= t))
        j, end = i + 1, frames[i + 1]
    h = end - frames[i]
    s = (t - frames[i]) / h
    return float((2 * s ** 3 - 3 * s ** 2 + 1) * values[i] + (s ** 3 - 2 * s ** 2 + s) * h * so[i]
                 + (3 * s ** 2 - 2 * s ** 3) * values[j] + (s ** 3 - s ** 2) * h * si[j])


def channel_at(keys, slopes_, t, period):
    """Value of a channel of a keys.json at frame t. keys = [[frame, value], ...] with the closing key; slopes_ = [[in, out], ...]
    of the same keys (step_polish.py) or None (slopes of the monotone curve)."""
    ks = [k for k in keys if k[0] < keys[0][0] + period]; fs, vs = [k[0] for k in ks], [k[1] for k in ks]
    if slopes_: return curve(fs, vs, t, [s[0] for s in slopes_[:len(ks)]], [s[1] for s in slopes_[:len(ks)]], period=period)
    return curve(fs, vs, t, period=period)


# ---------------------------------------------------------------- self-test
def _self_test():
    checks = []

    def ok(name, cond, note=""):
        checks.append(bool(cond)); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, note))

    cam = {"world": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 10, 1]], "focal": 50, "aperture": 50, "resx": 1000, "resy": 500}
    ok("project", np.allclose(project([[0, 0, 0], [1, 1, 0]], cam), [[500, 250], [600, 150]]))
    ok("behind the camera is nan", np.isnan(project([[0, 0, 20]], cam)).any())
    s, o, err = fit_map([[0, 0], [100, 50], [30, 80]], [[10, 5], [60, 45], [25, 69]])
    ok("fit_map", np.allclose(s, [0.5, 0.8]) and np.allclose(o, [10, 5]) and err < 1e-9)
    ok("2x slower: 100 frames -> 50", retime([0, 50, 100], 2.0) == [0, 25, 50])
    ok("first frame stays", retime([1, 25, 49], 2.0) == [1, 13, 25])
    k = slow_factor_fall(9.81 / 4)
    h, fps, video = 0.5, 24, 2 * 2 * math.sqrt(2 * 0.5 / 9.81) * 24   # flight of a 0.5 m jump, filmed 2x slower
    real = retime([0, video], k)[1]
    ok("retimed flight falls at 9.81", abs(8 * h / (real / fps) ** 2 - 9.81) < 1e-9, "k=%.2f" % k)
    ok("video faster than real gets longer", retime([0, 10], slow_factor_stride(1.0, 2.0))[1] == 20)
    g = gait(12, 24, 0.384, 0.180)
    ok("gait", abs(g["hz"] - 2) < 1e-9 and abs(g["speed"] - 0.768) < 1e-9 and abs(g["froude"] - 0.334) < 1e-3, str(g))
    ok("reach <-> bend", all(abs(bend_at(reach(b, 1, 0.8), 1, 0.8) - b) < 1e-6 for b in (90, 152, 168)))

    def leg(v):                                   # two bones in a plane: hip and knee angles -> foot
        a, b = math.radians(v[0]), math.radians(v[0] + v[1])
        return [math.sin(a) * 0.2 + math.sin(b) * 0.18, -math.cos(a) * 0.2 - math.cos(b) * 0.18]
    v, left, hit = solve(leg, [20, -40], leg([35, -70]))
    ok("solve reaches", hit and np.allclose(v, [35, -70], atol=0.05), "%.1e" % left)
    v, left, hit = solve(leg, [20, -40], [0.0, -0.5])
    ok("solve says it cannot reach", not hit and abs(left - 0.12) < 1e-3, "%.3f m short" % left)
    v, left, hit = solve(leg, [20, -40], leg([35, -70]), limits=[(0, 45), (-60, 0)])
    ok("solve respects the limits", not hit and -60 <= v[1] <= 0 and 0 <= v[0] <= 45)
    ok("stance_target", np.allclose(stance_target([0, 0, 0.1], 0.03, 5, 1), [0, 0, -0.02]))

    f, val = [1, 4, 5, 11], [0.0, 2.0, 2.2, -1.0]
    many = [curve(f, val, 1 + i / 20, period=16) for i in range(320)]
    ok("curve stays inside its keys", min(many) >= -1 - 1e-9 and max(many) <= 2.2 + 1e-9)
    ok("curve passes by its keys", all(abs(curve(f, val, a, period=16) - b) < 1e-9 for a, b in zip(f, val)))
    ok("cycle closes", abs(curve(f, val, 1, period=16) - curve(f, val, 17, period=16)) < 1e-12)
    ok("open curve", abs(curve([0, 10], [0, 5], 4) - 2) < 1e-9 and curve([0, 10], [0, 5], 99) == 5)
    print("%d checks, %d failed" % (len(checks), checks.count(False)))
    return all(checks)


if __name__ == "__main__":
    raise SystemExit(0 if _self_test() else 1)
