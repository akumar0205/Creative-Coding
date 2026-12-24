import colorsys
import math
import os
import random

import py5

# Japanese asanoha-style lattice (reference: red/cream fabric pattern),
# redrawn as fine lace napkins draped over four invisible balls,
# one in each quadrant, each in its own flat colour.
W, H = 3600, 4800  # 30x40 inch print ratio (3:4 portrait) at logical scale x3
PIXEL_DENSITY = 2  # PNG renders at 7200x9600 (~240 dpi at 30x40in) for MPix giclee

# -------------------------
# OUTPUT FILENAMES
# -------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PNG_FILE = os.path.join(SCRIPT_DIR, "asanoha_full.png")
SVG_FILE = os.path.join(SCRIPT_DIR, "asanoha_lines.svg")

# -------------------------
# PALETTE (HSB: Hue, Saturation, Brightness)
# -------------------------
# Cream paper ground with a subtle seeded grain (blotches,
# fibres, speckles; see draw_paper_texture). Thread is each
# ball's flat colour (BALL_HEX below) with no lighting/shading.
PAPER_HSB = (42, 14, 96)  # cream ground, approx #F5EBD3
PAPER_SEED = 424242
BLOTCH_COUNT = 90
FIBER_CLUSTERS = 850  # each cluster scatters a few locally-aligned curved fibres
SPECKLE_COUNT = 900

# -------------------------
# LATTICE GEOMETRY
# -------------------------
# Centres sit on a staggered lattice in unit steps of U:
#   centre (X, Y) exists when X is even and (X // 2 + Y) is even.
# Read as rows: rows are U apart, centres within a row are 4U apart,
# alternate rows offset by 2U. Each centre has 6 neighbours at
# (0, +-2U) and (+-2U, +-U) -- the shallow diagonals run at
# atan(1/2) = 26.57 degrees.
#
# Linework joins each centre to its 6 neighbours, and to the
# centroid of each of the 6 triangles its neighbours form around
# it. Centroid spokes split every neighbour triangle into three,
# giving 12 spokes per centre and the diamond cells between
# centre pairs.
#
# Centres are then displaced by a swell field: a handful of
# focal points, each pushing centres radially outward (a swell)
# or pulling them inward (a dimple) with a Gaussian falloff.
# Near a swell centre the lattice stretches evenly, so motifs
# swell larger around the point and squeeze in a ring beyond it;
# far from every focal point the lattice stays true. The field
# is smooth over hundreds of pixels, so the topology
# (neighbours, triangles) stays intact: neighbour links and
# centroids are computed from the displaced centres.
#
# Finally the fabric -- a square napkin -- is draped over an
# invisible ball (a grid of them across the page) and seen from the SIDE:
# the contact point is the ball's top pole, the viewer looks
# horizontally, and gravity runs down the page. Fabric within
# pi*R/2 of the contact point wraps the sphere from the pole
# (arc length preserved); beyond the equator it leaves the ball
# and hangs straight down, the front corner flapping down the
# ball's front face, the side corners beside it. Radiating
# folds gather as the cloth leaves the ball and scallop the
# hem. The drape is deliberately uneven, and different on every
# ball: each napkin sits at its own rotation and off-centre
# contact point, hangs longest in its own direction, and folds
# at its own count and depth. The hem is scalloped and the
# thread fades and thins toward it, so the edge reads as lace
# fabric rather than a hard cut. Cloth on
# the far side of the ball is occluded by it (the ball is
# invisible but still hides what is behind it, and far-side
# cloth is not drawn at all so no fragment floats below the
# silhouette); the ball itself gets no shading or outline,
# and outside the napkin the page stays blank ground.
#
# Colours are flat: every segment of a napkin takes its ball's
# exact hex colour, with no light or shading. Only the stroke
# weight thins toward the hem, keeping the lace edge soft.
# The paper is warm cream with a light grain, and the centre
# holes stay paper-coloured.
U = 18  # row spacing; 200 units across the canvas (denser than reference)
STROKE_W = 2.4
DOT_R = 0.19 * U  # ground-coloured hole where the 12 spokes meet

def _hex_to_hsb(hex_color):
    """'#FA0080' -> (hue 0-360, saturation 0-100, brightness 0-100)."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))
    hue, sat, bri = colorsys.rgb_to_hsv(r, g, b)
    return (hue * 360, sat * 100, bri * 100)


# Invisible balls in a GRID_COLS x GRID_ROWS grid, row-major.
# Colour is by row, cycling through the four colours: mirrored
# pairs share a colour, so the page is symmetric left-to-right.
# The fabric disc that wraps a ball's top hemisphere has
# radius pi*R/2.
BALL_R = 174.0
GRID_COLS = 5
GRID_ROWS = 10
BALL_CENTRES = [
    (int((col + 0.5) * W / GRID_COLS), int((row + 0.5) * H / GRID_ROWS))
    for row in range(GRID_ROWS)
    for col in range(GRID_COLS)
]
BALL_HEX = ["#FA0080", "#00DDFA", "#FADD00", "#A59837"]
BALL_CYCLE = [
    BALL_HEX[row % len(BALL_HEX)]
    for row in range(GRID_ROWS)
    for col in range(GRID_COLS)
]
BALL_HSB = [_hex_to_hsb(c) for c in BALL_CYCLE]
FABRIC_R = math.pi / 2 * BALL_R

# Napkin: square cloth in coords rotated 45 degrees (p, q), so
# its corners point left/right (page horizontal) and front/back
# (toward/away from the side viewer). Half-side L in cloth
# coords; corners sit at fabric distance sqrt(2)*L.
NAPKIN_L = 285.0  # base napkin half-side; each ball scales it slightly (below)
HANG_SCALE = 1.0  # hanging cloth drops this many px per fabric px (side view: full length)
HEM_WAVE_AMP = 9.0  # low-frequency unevenness in the hanging hem, px


def _make_drapes():
    """Seeded per-ball drape character, one per grid ball.

    Every napkin drapes differently: its own rotation on the
    ball, off-centre contact point, longest-hang direction and
    amount, fold count/depth/phase, hem phase and cloth size.
    """
    rng = random.Random(91827364)
    drapes = []
    for _ in range(GRID_COLS * GRID_ROWS):
        pole_angle = rng.uniform(0, 2 * math.pi)
        pole_r = rng.uniform(27, 48)
        drapes.append(
            dict(
                rot=rng.uniform(-0.5, 0.5),
                pole=(pole_r * math.cos(pole_angle), pole_r * math.sin(pole_angle)),
                hang_dir=rng.uniform(0, 2 * math.pi),
                hang_asym=rng.uniform(0.30, 0.48),
                fold_count=rng.randint(8, 12),
                fold_phase=rng.uniform(0, 2 * math.pi),
                fold_amp=rng.uniform(6.6, 9.6),
                hem_phase=rng.uniform(0, 2 * math.pi),
                napkin_l=NAPKIN_L * rng.uniform(0.92, 1.06),
            )
        )
    return drapes


BALL_DRAPES = _make_drapes()

SWELL_SEED = 20241224
SWELL_COLS = 5  # focal points sit on a jittered 5x5 grid (25 swells)
SWELL_ROWS = 5
SWELL_JITTER = 225.0  # max offset of a focal point from its cell centre, px
SWELL_AMP_U = 5.3  # displacement scale per swell, in units of U (signed); ~95px at this canvas scale
SWELL_SIGMA_MIN = 300.0  # focal falloff radius range, in pixels
SWELL_SIGMA_MAX = 510.0

NEIGHBOURS = [(0, -2), (2, -1), (2, 1), (0, 2), (-2, 1), (-2, -1)]


def _swell_points():
    """Seeded focal points as (x, y, sigma, signed_amp_px) tuples.

    One jittered focal point per cell of a SWELL_COLS x SWELL_ROWS
    grid spanning the canvas (with bleed), so swells cover the
    whole plot instead of clustering by chance.
    """
    rng = random.Random(SWELL_SEED)
    swells = []
    cell_w = (W + 200) / SWELL_COLS
    cell_h = (H + 200) / SWELL_ROWS
    for row in range(SWELL_ROWS):
        for col in range(SWELL_COLS):
            cx = -100 + (col + 0.5) * cell_w
            cy = -100 + (row + 0.5) * cell_h
            sx = cx + rng.uniform(-SWELL_JITTER, SWELL_JITTER)
            sy = cy + rng.uniform(-SWELL_JITTER, SWELL_JITTER)
            sigma = rng.uniform(SWELL_SIGMA_MIN, SWELL_SIGMA_MAX)
            sign = rng.choice((-1, 1))
            amp = sign * SWELL_AMP_U * U * rng.uniform(0.7, 1.15)
            swells.append((sx, sy, sigma, amp))
    return swells


def _swell_displacement(x, y, swells):
    """Radial swell displacement at (x, y), summed over focal points.

    Each swell contributes amp * ((p - c) / sigma) *
    exp(-|p - c|^2 / (2 sigma^2)): zero at the focal point itself,
    peaking one sigma out, and vanishing far away. Positive amp
    pushes centres outward (lattice swells); negative pulls them
    inward (dimple).
    """
    dx_total = 0.0
    dy_total = 0.0
    for sx, sy, sigma, amp in swells:
        vx = x - sx
        vy = y - sy
        falloff = math.exp(-(vx * vx + vy * vy) / (2 * sigma * sigma))
        dx_total += amp * (vx / sigma) * falloff
        dy_total += amp * (vy / sigma) * falloff
    return dx_total, dy_total


def _cloth_coords(x, y, cx, cy, rot):
    """Fabric point in napkin coords (p, q): rotated by rot, then 45 degrees."""
    u = x - cx
    v = y - cy
    ur = math.cos(rot) * u + math.sin(rot) * v
    vr = -math.sin(rot) * u + math.cos(rot) * v
    return ((ur + vr) / math.sqrt(2), (ur - vr) / math.sqrt(2))


def _hem_limit(p, q, cfg):
    """Scalloped hem limit at cloth coords (p, q): lace edge, not a straight cut."""
    if abs(p) >= abs(q):
        return cfg["napkin_l"] * (1 + 0.045 * math.sin(q * 0.045 + cfg["hem_phase"]))
    return cfg["napkin_l"] * (
        1 + 0.045 * math.sin(p * 0.045 + cfg["hem_phase"] * 1.7)
    )


def _in_napkin(x, y, cx, cy, cfg, margin=0.0):
    p, q = _cloth_coords(x, y, cx, cy, cfg["rot"])
    return max(abs(p), abs(q)) <= _hem_limit(p, q, cfg) + margin


def _smoothstep(edge0, edge1, x):
    t = (x - edge0) / (edge1 - edge0)
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _napkin_map(x, y, cx, cy, cfg):
    """Map a fabric point to (page_point, depth) in side view.

    Fabric coords relative to this ball's contact point (offset
    from the napkin centre by cfg pole): u runs page-right over
    the ball's top, v runs toward the viewer (front). Fabric
    polar coords (s, phi) wrap the sphere from its top pole:
    polar angle theta = s/R, horizontal radius R*sin(theta)
    along the fabric azimuth, height R*cos(theta). Beyond the
    equator (s > pi*R/2) the cloth hangs straight down from the
    equator point, longest toward cfg hang_dir and with a wavy
    hem. Folds (cfg count/depth/phase) perturb s before mapping,
    gathering from s=195 outward with irregular depth and
    spacing. Depth is the toward-viewer world coordinate.
    """
    u = x - (cx + cfg["pole"][0])
    v = y - (cy + cfg["pole"][1])
    s = math.hypot(u, v)
    if s < 1e-9:
        return (cx, cy - BALL_R), 0.0
    phi = math.atan2(v, u)
    fold_w = _smoothstep(195.0, FABRIC_R + 99.0, s)
    fold_amp = cfg["fold_amp"] * (0.7 + 0.5 * (0.5 + 0.5 * math.sin(phi + 2.0)))
    fold_phase = cfg["fold_phase"] + 1.2 * math.sin(2 * phi + 0.5)
    s_eff = s + fold_amp * math.sin(cfg["fold_count"] * phi + fold_phase) * fold_w
    s_eff = max(s_eff, 0.0)
    dir_u = u / s
    dir_v = v / s
    if s_eff <= FABRIC_R:
        theta = s_eff / BALL_R
        horiz = BALL_R * math.sin(theta)
        world_x = horiz * dir_u
        depth = horiz * dir_v
        world_z = BALL_R * math.cos(theta)
    else:
        world_x = BALL_R * dir_u
        depth = BALL_R * dir_v
        hang_dir_dot = dir_u * math.cos(cfg["hang_dir"]) + dir_v * math.sin(
            cfg["hang_dir"]
        )
        hang = (s_eff - FABRIC_R) * HANG_SCALE * (1 + cfg["hang_asym"] * hang_dir_dot)
        hem_w = _smoothstep(FABRIC_R, FABRIC_R + 600.0, s)
        world_z = -hang - HEM_WAVE_AMP * math.sin(3 * phi + cfg["hem_phase"]) * hem_w
    return (cx + world_x, cy - world_z), depth


def _is_visible(page, depth, cx, cy):
    """True if a mapped point is on the viewer side of the ball.

    Far-side cloth (depth < 0) is not drawn at all: bits of it
    peeking out from behind/below the silhouette would appear
    as floating fragments disconnected from their napkin. On
    the viewer side, cloth inside the silhouette disc must
    also lie at or in front of the sphere's front surface.
    """
    if depth < -1.0:
        return False
    rx = page[0] - cx
    rz = cy - page[1]
    r2 = rx * rx + rz * rz
    if r2 >= BALL_R * BALL_R:
        return True
    front_depth = math.sqrt(BALL_R * BALL_R - r2)
    return depth >= front_depth - 1.0


def _hem_weight(fx, fy, cx, cy, cfg):
    """Stroke-weight multiplier at a fabric point.

    Thread colour is the ball's flat hex colour everywhere
    (no light, no shading); only the weight thins toward the
    scalloped hem, so the edge dissolves like lace instead
    of ending in a hard cut of full-weight thread.
    """
    p, q = _cloth_coords(fx, fy, cx, cy, cfg["rot"])
    hem_dist = _hem_limit(p, q, cfg) - max(abs(p), abs(q))
    fade = _smoothstep(0.0, 165.0, hem_dist)
    return round((0.55 + 0.45 * fade) * 20) / 20


def _clip_segment_to_napkin(a, b, cx, cy, cfg):
    """Clip a fabric segment to the square napkin (Liang-Barsky).

    Done in cloth coords (p, q) where the napkin is axis-aligned.
    The clip bound is the straight square at 1.06x the hem limit;
    the scalloped hem itself is applied per-subsegment in
    _page_edges. Returns clipped fabric endpoints, or None.
    """
    limit = cfg["napkin_l"] * 1.06
    pa, qa = _cloth_coords(a[0], a[1], cx, cy, cfg["rot"])
    pb, qb = _cloth_coords(b[0], b[1], cx, cy, cfg["rot"])
    dp = pb - pa
    dq = qb - qa
    t0, t1 = 0.0, 1.0
    for start, delta in ((pa, dp), (qa, dq)):
        if abs(delta) < 1e-12:
            if start < -limit or start > limit:
                return None
            continue
        ta = (-limit - start) / delta
        tb = (limit - start) / delta
        if ta > tb:
            ta, tb = tb, ta
        t0 = max(t0, ta)
        t1 = min(t1, tb)
        if t0 > t1:
            return None

    def to_fabric(p, q):
        # Inverse of _cloth_coords: undo the 45 degrees, then the rotation.
        ur = (p + q) / math.sqrt(2)
        vr = (p - q) / math.sqrt(2)
        return (
            cx + math.cos(cfg["rot"]) * ur - math.sin(cfg["rot"]) * vr,
            cy + math.sin(cfg["rot"]) * ur + math.cos(cfg["rot"]) * vr,
        )

    return (
        to_fabric(pa + dp * t0, qa + dq * t0),
        to_fabric(pa + dp * t1, qa + dq * t1),
    )


def _page_edges(a, b, cx, cy, base_hsb, cfg):
    """Visible page-space subsegments for a fabric edge.

    Clipped to the napkin, then subdivided so subsegments
    hidden behind the ball or beyond the scalloped hem can be
    dropped individually. Each subsegment carries the ball's
    flat thread colour and its hem weight multiplier.
    """
    clipped = _clip_segment_to_napkin(a, b, cx, cy, cfg)
    if clipped is None:
        return []
    (ax, ay), (bx, by) = clipped
    length = math.hypot(bx - ax, by - ay)
    n = max(1, int(length / 18.0))
    points = []
    for i in range(n + 1):
        t = i / n
        points.append(_napkin_map(ax + (bx - ax) * t, ay + (by - ay) * t, cx, cy, cfg))
    segments = []
    for i in range(n):
        (pa, da), (pb, db) = points[i], points[i + 1]
        mid_fx = ax + (bx - ax) * (i + 0.5) / n
        mid_fy = ay + (by - ay) * (i + 0.5) / n
        if not _in_napkin(mid_fx, mid_fy, cx, cy, cfg):
            continue
        mid_page, mid_depth = _napkin_map(mid_fx, mid_fy, cx, cy, cfg)
        if _is_visible(mid_page, mid_depth, cx, cy):
            segments.append(
                (pa, pb, base_hsb, _hem_weight(mid_fx, mid_fy, cx, cy, cfg))
            )
    return segments


def _build_one_ball(bcx, bcy, base_hsb, cfg, swells):
    """Return (dots, edges) for one napkin draped on one ball.

    Topology comes from the ideal lattice; fabric positions come
    from centres displaced by the swell field, then draped as a
    napkin over this ball in side view. Dots are small page-space
    polygons: fabric circles mapped through the drape.
    """
    x_lo = int((bcx - 1350) / U)
    x_hi = int((bcx + 1350) / U)
    y_lo = int((bcy - 1350) / U)
    y_hi = int((bcy + 1350) / U)
    # Keep only lattice points inside this napkin (plus a margin
    # for swell displacement); edges are clipped to the hem later.
    centres_u = [
        (x, y)
        for x in range(x_lo, x_hi + 1, 2)
        for y in range(y_lo, y_hi + 1)
        if (x // 2 + y) % 2 == 0 and _in_napkin(x * U, y * U, bcx, bcy, cfg, margin=180)
    ]
    centre_set = set(centres_u)

    edges_u = set()
    # Centre-to-neighbour edges, deduplicated.
    for cx, cy in centres_u:
        for dx, dy in NEIGHBOURS:
            n = (cx + dx, cy + dy)
            if n in centre_set:
                edges_u.add(tuple(sorted(((cx, cy), n))))

    # Centre-to-centroid edges: one centroid per neighbour triangle.
    neighbour_pairs = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)]
    triangles = set()
    for cx, cy in centres_u:
        for i, j in neighbour_pairs:
            a = (cx + NEIGHBOURS[i][0], cy + NEIGHBOURS[i][1])
            b = (cx + NEIGHBOURS[j][0], cy + NEIGHBOURS[j][1])
            if a in centre_set and b in centre_set:
                triangles.add(tuple(sorted(((cx, cy), a, b))))

    # Displace each centre by the swell field at its ideal
    # lattice position: smooth radial pushes around focal points.
    displaced = {}
    for cx, cy in centres_u:
        x, y = cx * U, cy * U
        dx, dy = _swell_displacement(x, y, swells)
        displaced[(cx, cy)] = (x + dx, y + dy)

    # Fabric edges (centre-centre and centre-centroid), then drape.
    fabric_edges = [(displaced[a], displaced[b]) for a, b in edges_u]
    for tri in triangles:
        pts = [displaced[p] for p in tri]
        centroid = (
            sum(p[0] for p in pts) / 3,
            sum(p[1] for p in pts) / 3,
        )
        for p in pts:
            fabric_edges.append((p, centroid))

    # Centre dots: fabric circles mapped through the drape as
    # small polygons (visible centres only).
    dots = []
    for c in centres_u:
        fx, fy = displaced[c]
        if not _in_napkin(fx, fy, bcx, bcy, cfg):
            continue
        page, depth = _napkin_map(fx, fy, bcx, bcy, cfg)
        if not _is_visible(page, depth, bcx, bcy):
            continue
        poly = []
        for k in range(10):
            t = 2 * math.pi * k / 10
            pt, _ = _napkin_map(
                fx + DOT_R * math.cos(t), fy + DOT_R * math.sin(t), bcx, bcy, cfg
            )
            poly.append(pt)
        dots.append(poly)

    edges = []
    for a, b in fabric_edges:
        edges.extend(_page_edges(a, b, bcx, bcy, base_hsb, cfg))
    return dots, edges


def build_geometry():
    """Return (dots, edges) for all grid balls combined.

    Each ball gets its own napkin in its own flat colour; the
    swell field is shared across the page.
    """
    swells = _swell_points()
    dots = []
    edges = []
    for (bcx, bcy), base_hsb, cfg in zip(BALL_CENTRES, BALL_HSB, BALL_DRAPES):
        ball_dots, ball_edges = _build_one_ball(bcx, bcy, base_hsb, cfg, swells)
        dots.extend(ball_dots)
        edges.extend(ball_edges)
    return dots, edges


class AsanohaSketch(py5.Sketch):
    def draw_background(self):
        self.background(*PAPER_HSB)

    def draw_paper_texture(self):
        """Seeded natural paper grain for large printing.

        Three layers, all low-contrast near the paper tone:
        irregular two-step tonal blotches (no hard ellipse
        edges), clustered slightly-curved fibres with locally
        coherent lay direction (like real laid/handmade paper,
        not uniform dashes), and scarce faint irregular flecks
        instead of dot speckles. The same seed runs for PNG
        and SVG, so both carry identical texture; lace is
        drawn over it afterwards.
        """
        rng = random.Random(PAPER_SEED)
        self.push_style()
        # Tonal blotches: wobbly polygons, outer faint ring plus
        # a smaller slightly stronger core softens the edge.
        self.no_stroke()
        for _ in range(BLOTCH_COUNT):
            cx = rng.uniform(0, W)
            cy = rng.uniform(0, H)
            rx = rng.uniform(180, 780)
            ry = rx * rng.uniform(0.45, 0.85)
            rot = rng.uniform(0, math.pi)
            hue = rng.uniform(38, 47)
            sat = rng.uniform(8, 16)
            bri = rng.uniform(92, 99) if rng.random() < 0.5 else rng.uniform(90, 95)
            alpha = rng.uniform(4, 8)
            verts = []
            for k in range(12):
                t = 2 * math.pi * k / 12
                jitter = rng.uniform(0.82, 1.18)
                lx = rx * jitter * math.cos(t)
                ly = ry * jitter * math.sin(t)
                verts.append(
                    (
                        cx + lx * math.cos(rot) - ly * math.sin(rot),
                        cy + lx * math.sin(rot) + ly * math.cos(rot),
                    )
                )
            for scale, a in ((1.0, alpha), (0.62, alpha + 3)):
                self.fill(hue, sat, bri, a)
                self.begin_shape()
                for vx, vy in verts:
                    self.vertex(cx + (vx - cx) * scale, cy + (vy - cy) * scale)
                self.end_shape(self.CLOSE)
        # Curved fibres in locally-aligned clusters.
        self.stroke_cap(py5.ROUND)
        self.no_fill()
        for _ in range(FIBER_CLUSTERS):
            ccx = rng.uniform(0, W)
            ccy = rng.uniform(0, H)
            base_angle = rng.uniform(-0.4, 0.4) + rng.gauss(0, 0.3)
            for _ in range(rng.randint(4, 8)):
                x = ccx + rng.gauss(0, 78)
                y = ccy + rng.gauss(0, 42)
                length = rng.uniform(24, 66)
                angle = base_angle + rng.gauss(0, 0.18)
                bend = rng.uniform(-6, 6)
                ex = x + length * math.cos(angle)
                ey = y + length * math.sin(angle)
                mx = (x + ex) / 2 - bend * math.sin(angle)
                my = (y + ey) / 2 + bend * math.cos(angle)
                self.stroke(
                    rng.uniform(38, 48),
                    rng.uniform(10, 20),
                    rng.uniform(90, 99),
                    rng.uniform(22, 42),
                )
                self.stroke_weight(rng.uniform(1.8, 3.3))
                self.begin_shape()
                self.vertex(x, y)
                self.vertex(mx, my)
                self.vertex(ex, ey)
                self.end_shape()
        # Scarce faint flecks: tiny dashes, never perfect dots.
        for _ in range(SPECKLE_COUNT):
            x = rng.uniform(0, W)
            y = rng.uniform(0, H)
            length = rng.uniform(4.5, 10.5)
            angle = rng.uniform(0, 2 * math.pi)
            self.stroke(
                rng.uniform(38, 48),
                rng.uniform(10, 18),
                rng.uniform(88, 94),
                rng.uniform(25, 40),
            )
            self.stroke_weight(rng.uniform(1.8, 3.0))
            self.line(x, y, x + length * math.cos(angle), y + length * math.sin(angle))
        self.pop_style()

    def draw_pattern(self):
        self.push_style()
        self.stroke_weight(STROKE_W)
        self.stroke_cap(py5.ROUND)
        self.stroke_join(py5.ROUND)
        self.no_fill()
        last_weight_mult = None
        for (x1, y1), (x2, y2), thread_hsb, weight_mult in self.edges:
            if weight_mult != last_weight_mult:
                self.stroke_weight(STROKE_W * weight_mult)
                last_weight_mult = weight_mult
            self.stroke(*thread_hsb)
            self.line(x1, y1, x2, y2)
        # Centre holes: ground-coloured polygons (fabric circles
        # mapped through the drape) over the spoke crossings.
        self.no_stroke()
        self.fill(*PAPER_HSB)
        for poly in self.dots:
            self.begin_shape()
            for px, py in poly:
                self.vertex(px, py)
            self.end_shape(self.CLOSE)
        self.pop_style()

    def export_svg(self):
        self.begin_record(py5.SVG, SVG_FILE)
        self.color_mode(py5.HSB, 360, 100, 100, 100)
        # Ground included so the vector matches the raster
        # exactly, dots and all.
        self.no_stroke()
        self.fill(*PAPER_HSB)
        self.rect(0, 0, W, H)
        self.draw_paper_texture()
        self.draw_pattern()
        self.end_record()

    def settings(self):
        self.size(W, H)
        self.pixel_density(PIXEL_DENSITY)

    def setup(self):
        self.color_mode(py5.HSB, 360, 100, 100, 100)
        self.no_loop()

        # Build the (seeded, swelling, draped) geometry once so
        # the PNG and SVG exports share identical positions.
        self.dots, self.edges = build_geometry()

        self.draw_background()
        self.draw_paper_texture()
        self.draw_pattern()

        self.save(PNG_FILE)
        print(f"Saved PNG: {PNG_FILE}")
        self.export_svg()
        print(f"Saved SVG: {SVG_FILE}")


AsanohaSketch().run_sketch()
