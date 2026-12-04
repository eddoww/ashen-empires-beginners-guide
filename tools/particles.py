"""Draw a creature that is only particles, as the client does (RE docs 11, section 3.8): a mode-1 emitter that
follows the creature, simulated for a few seconds, its particles added together on black."""
import math
import random

from PIL import Image

POS_SCALE, VEL_SCALE = 1 / 32, 1 / 32768  # mode 1


def frame(definition, sprite_rgba, seconds=4.0, fps=60, seed=7):
    """definition: a Data15 row. sprite_rgba: the particle's picture (PIL RGBA). -> PIL RGBA, cropped."""
    rnd = random.Random(seed).random
    rate = max(definition["rate"], 1) * max(definition.get("mult", 0), 1)
    life = 0 if definition["life"] == 100000000 else definition["life"] * 0.0166
    plife = 0 if definition["dur"] == 100000000 else definition["dur"] * 0.0166
    rng = (definition["rngx"], definition["rngz"], definition["rngy"])  # sic: x, z, y
    rlen = math.sqrt(sum(v * v for v in rng)) or 0.0
    rdir = tuple(v / rlen for v in rng) if rlen else (0.0, 0.0, 0.0)
    frc = (definition["frcx"], definition["frcy"], definition["frcz"])
    flen = math.sqrt(sum(v * v for v in frc)) or 0.0
    fdir = tuple(v / flen for v in frc) if flen else (0.0, 0.0, 0.0)
    gravity = definition["gvty"] / 10
    jitter = definition["frc"]
    if life:  # an emitter that stops: take the picture while it still runs
        seconds = min(seconds, life * 0.8)
    particles, acc, age, dt = [], 0.0, 0.0, 1 / fps
    while age < seconds:
        if life == 0 or age < life:
            acc += dt
            n = int(acc * rate)
            if n > 0:
                acc = 0
                for _ in range(n):
                    p_life = plife + rnd() * plife / 3
                    rx, ry, rz = rdir
                    r1, r2, r3 = rnd(), rnd(), rnd()
                    pos = [(1 - 2 * r3) * rx * rlen * POS_SCALE, (1 - 2 * r2) * ry * rlen * POS_SCALE,
                           (1 - 2 * r1) * rz * rlen * POS_SCALE]
                    jz, jy, jx = [(1 - 2 * rnd()) * jitter for _ in range(3)]
                    dz = 2 * rnd() * fdir[2] - fdir[0] if fdir[2] else 0
                    dy = 1 - 2 * rnd() if fdir[1] else 0
                    dx = 1 - 2 * rnd() if fdir[0] else 0
                    vel = [(flen * dx + jx) * VEL_SCALE, (flen * dy + jy) * VEL_SCALE,
                           (flen * dz + jz) * VEL_SCALE + gravity]
                    particles.append([p_life, 0.0, pos, vel])
        age += dt
        alive = []
        for p in particles:
            if p[0] == 0 or p[1] < p[0]:
                d = p[0] - p[1] if p[0] and p[0] - p[1] <= dt else dt
                p[1] += d
                p[2] = [a + d * v for a, v in zip(p[2], p[3])]
                alive.append(p)
        particles = alive
    size = 160
    canvas = [[0.0, 0.0, 0.0] for _ in range(size * size)]
    w, h = sprite_rgba.size
    pixels = sprite_rgba.load()
    centred = definition.get("flag", 0) & 1
    for p in particles:
        x, y, z = p[2]
        ty = y * 26
        sx = x * 39 - ty * 0.5
        sy = z * 26 + ty
        ox = int(size / 2 + sx - (w / 2 if centred else 0))
        oy = int(size / 2 + sy - (h / 2 if centred else 0))
        for j in range(h):
            for i in range(w):
                r, g, b, a = pixels[i, j]
                if not a:
                    continue
                X, Y = ox + i, oy + j
                if 0 <= X < size and 0 <= Y < size:
                    c = canvas[Y * size + X]
                    c[0] += r; c[1] += g; c[2] += b
    # Additive light on a dark world: show it at the exposure where its brightest point is white.
    peak = max(max(c) for c in canvas) or 1.0
    gain = min(255.0 / peak, 8.0)
    out = Image.new("RGBA", (size, size))
    data = []
    for c in canvas:
        r, g, b = (min(255.0, v * gain) for v in c)
        m = max(r, g, b)
        data.append((0, 0, 0, 0) if m < 4 else (int(r * 255 / m), int(g * 255 / m), int(b * 255 / m), int(m)))
    out.putdata(data)
    box = out.getbbox()
    return out.crop(box) if box else out
