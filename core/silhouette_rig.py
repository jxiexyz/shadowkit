"""2D pivot-rigged true-silhouette puppets for the kelir_malam style.

Every figure is a hierarchy of rigid parts (torso, upper arm, forearm, thigh, shin,
foot, head) that rotate around shoulder / elbow / hip / knee / ankle pivots. Poses are
continuous functions of time, so the renderer can evaluate them on every frame
(30 fps fluid motion) instead of swapping whole-body sprites.

Local units: 1.0 = standing height of the figure. Origin = ground point below the
hip, +x = facing direction, +y = up. Angles are degrees measured from "hanging
straight down", positive = rotated toward the facing direction.
"""

from math import sin, cos, radians, degrees, atan2, acos, hypot, pi
from PIL import Image, ImageDraw, ImageColor
from .easing import clamp, smoothstep

SS = 3  # supersampling factor for anti-aliased edges

# Base proportions (fraction of standing height)
P = dict(
    thigh=0.255,
    shin=0.245,
    ankle=0.035,
    torso=0.30,
    neck=0.035,
    head=0.068,  # head radius
    upper_arm=0.175,
    forearm=0.165,
    hand=0.035,
    foot=0.075,
    limb=0.042,  # limb thickness at the root
)

BUILDS = {
    "adult": dict(height=1.0, width=1.0, hunch=0.0),
    "tall": dict(height=1.1, width=0.92, hunch=0.0),
    "stout": dict(height=0.98, width=1.25, hunch=0.0),
    "slim": dict(height=0.99, width=0.85, hunch=0.0),
    "elder": dict(height=0.93, width=0.95, hunch=9.0),
    "kid": dict(height=0.7, width=0.85, hunch=0.0),
}


def _rot(v, deg):
    """Rotate a 'down' unit vector by deg toward +x. Returns (dx, dy) in y-up space."""
    a = radians(deg)
    return (v * sin(a), -v * cos(a))


def _add(p, d):
    return (p[0] + d[0], p[1] + d[1])


def two_bone_ik(root, target, l1, l2, bend_forward=True):
    """Solve a 2-bone chain. Returns (upper_angle, lower_angle) in rig degrees."""
    dx, dy = target[0] - root[0], target[1] - root[1]
    d = clamp(hypot(dx, dy), 1e-6, l1 + l2 - 1e-6)
    base = degrees(atan2(dx, -dy))  # angle from straight down toward +x
    a = degrees(acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)))
    upper = base + (a if bend_forward else -a)
    knee = _add(root, _rot(l1, upper))
    lower = degrees(atan2(target[0] - knee[0], -(target[1] - knee[1])))
    return upper, lower


# --------------------------------------------------------------------------- poses
def neutral():
    return dict(
        lean=0.0,          # torso rotation (forward +)
        head=0.0,
        hip_y=None,        # None = auto plant feet on ground
        legs=[(0.0, 0.0), (0.0, 0.0)],   # (thigh, shin) absolute angles, near/far
        arms=[(4.0, 14.0), (-4.0, 10.0)],  # (upper, forearm) absolute angles
        feet=[0.0, 0.0],   # extra foot pitch
        bike=None,
        seat=None,
    )


def walk_pose(phase, amp=1.0, lean=3.0, arm_amp=1.0):
    """Pendulum legs with knee bend on the swing, counter-swinging arms."""
    p = neutral()
    legs = []
    arms = []
    for k in (0, 1):
        ph = phase + k * pi
        thigh = 24 * amp * sin(ph)
        swing = 0.5 + 0.5 * cos(ph)  # 1 while the leg travels forward
        knee = (6 + 44 * smoothstep(swing) * max(0.0, sin(ph + 1.35))) * amp
        shin = thigh - knee
        legs.append((thigh, shin))
        upper = -20 * arm_amp * sin(ph) + 3
        arms.append((upper, upper + 12 + 10 * max(0.0, -sin(ph)) * arm_amp))
    p.update(legs=legs, arms=arms, lean=lean, head=-lean * 0.4)
    p["feet"] = [8 * max(0.0, sin(phase + k * pi + 0.6)) for k in (0, 1)]
    return p


def idle_pose(t, strength=1.0):
    p = neutral()
    br = sin(2 * pi * t / 3.4) * strength
    sway = sin(2 * pi * t / 5.3 + 0.7) * strength
    p.update(
        lean=1.2 * br + 0.6 * sway,
        head=0.9 * sway,
        arms=[(3 + 1.4 * br, 14 + 2 * br), (-3 + 1.1 * br, 10 + 2 * br)],
        legs=[(2.0, 0.0), (-2.0, 0.0)],
    )
    return p


def pull_pose(phase):
    p = walk_pose(phase, amp=0.8, lean=19, arm_amp=0.0)
    hold = 2.5 * sin(phase * 2)
    # both hands drag a rope behind the hip; the torso leans into the load
    p["arms"] = [(-34 + hold, -14 + hold), (-28 + hold, -8 + hold)]
    return p


def sit_pose(t, strength=1.0):
    p = neutral()
    br = sin(2 * pi * t / 3.6) * strength
    p.update(
        lean=6 + 1.2 * br,
        head=4 + 0.8 * br,
        legs=[(84.0, 4.0), (80.0, -2.0)],
        arms=[(28 + br, 70 + br), (24 + br, 66 + br)],
    )
    p["seat"] = True
    return p


def kneel_pose(t, strength=1.0):
    p = neutral()
    br = sin(2 * pi * t / 3.8) * strength
    p.update(lean=8 + br, head=6, legs=[(60.0, 160.0), (52.0, 150.0)], arms=[(20, 50), (16, 46)])
    return p


def pose_at(action, t, phase=None, strength=1.0):
    """Continuous pose for an action at time t (seconds)."""
    if action in ("walk", "run", "backstep", "carry"):
        ph = phase if phase is not None else 2 * pi * t / 1.15
        if action == "run":
            return walk_pose(ph, amp=1.4, lean=11, arm_amp=1.5)
        return walk_pose(ph, amp=1.0 * strength, lean=3.0)
    if action in ("pull", "pull_cloth", "push"):
        return pull_pose(phase if phase is not None else 2 * pi * t / 1.4)
    if action in ("sit", "sit_shock"):
        return sit_pose(t, strength)
    if action in ("kneel",):
        return kneel_pose(t, strength)
    if action in ("point", "reach", "open_door", "close_door"):
        p = idle_pose(t, strength * 0.5)
        lift = smoothstep(t / 1.2)
        p["arms"][0] = (8 + 70 * lift, 14 + 70 * lift)
        p["lean"] += 3 * lift
        return p
    if action in ("fear", "backstep", "turn_head", "look_back", "head_tilt"):
        p = idle_pose(t, strength * 0.5)
        k = smoothstep(t / 0.8)
        p["lean"] -= 5 * k
        p["head"] -= 8 * k
        p["arms"] = [(18 * k + 3, 60 * k + 14), (14 * k - 3, 50 * k + 10)]
        return p
    if action == "sweep":
        p = idle_pose(t, strength * 0.5)
        s = sin(2 * pi * t / 1.2)
        p["lean"] = 14 + 3 * s
        p["arms"] = [(40 + 16 * s, 30 + 20 * s), (34 + 16 * s, 24 + 20 * s)]
        return p
    if action in ("freeze", "motionless", "stand", "absence"):
        p = idle_pose(t, 0.25 if action != "motionless" else 0.0)
        return p
    return idle_pose(t, strength)


# --------------------------------------------------------------------------- skeleton
def skeleton(pose, build="adult", design=None):
    """Forward kinematics -> dict of joint positions in local units (y up)."""
    b = BUILDS.get(build, BUILDS["adult"])
    ratios=(design or {}).get("proportions",{})
    leg_k=ratios.get("leg_length",1.)
    arm_k=ratios.get("arm_length",1.)
    torso=P["torso"]-(P["thigh"]+P["shin"])*(leg_k-1)
    lean = pose["lean"] + b["hunch"]
    joints = {}
    hip = (0.0, 0.0)
    legs = []
    for thigh, shin in pose["legs"]:
        knee = _add(hip, _rot(P["thigh"]*leg_k, thigh))
        ankle = _add(knee, _rot(P["shin"]*leg_k, shin))
        legs.append((knee, ankle))
    # Plant the lowest ankle on the ground (auto hip height -> natural bob)
    if pose.get("hip_y") is not None:
        hip_y = pose["hip_y"]
    else:
        hip_y = P["ankle"] - min(a[1] for _, a in legs)
    if pose.get("seat"):
        hip_y = 0.29
    joints["hip"] = (0.0, hip_y)
    joints["legs"] = [
        ((k[0], k[1] + hip_y), (a[0], a[1] + hip_y)) for k, a in legs
    ]
    up = (torso * sin(radians(lean)), torso * cos(radians(lean)))
    neck = (joints["hip"][0] + up[0], joints["hip"][1] + up[1])
    shoulder = (
        joints["hip"][0] + up[0] * 0.92,
        joints["hip"][1] + up[1] * 0.92,
    )
    head_dir = radians(lean + pose["head"])
    head = (
        neck[0] + (P["neck"] + P["head"]) * sin(head_dir),
        neck[1] + (P["neck"] + P["head"]) * cos(head_dir),
    )
    joints.update(neck=neck, shoulder=shoulder, head=head, lean=lean, head_angle=lean + pose["head"])
    arms = []
    for upper, fore in pose["arms"]:
        elbow = _add(shoulder, _rot(P["upper_arm"]*arm_k, upper))
        wrist = _add(elbow, _rot(P["forearm"]*arm_k, fore))
        arms.append((elbow, wrist))
    joints["arms"] = arms
    joints["feet"] = pose.get("feet", [0, 0])
    return joints


# --------------------------------------------------------------------------- drawing
class Pen:
    """Maps local units to supersampled pixels and draws filled silhouette shapes."""

    def __init__(self, draw, ox, oy, scale, facing, fill):
        self.d, self.ox, self.oy, self.s, self.f, self.fill = draw, ox, oy, scale, facing, fill

    def pt(self, p):
        return (self.ox + p[0] * self.s * self.f, self.oy - p[1] * self.s)

    def circle(self, c, r):
        x, y = self.pt(c)
        r *= self.s
        self.d.ellipse((x - r, y - r, x + r, y + r), fill=self.fill)

    def ellipse(self, c, rx, ry):
        x, y = self.pt(c)
        self.d.ellipse((x - rx * self.s, y - ry * self.s, x + rx * self.s, y + ry * self.s), fill=self.fill)

    def poly(self, pts, fill=None):
        self.d.polygon([self.pt(p) for p in pts], fill=fill or self.fill)

    def limb(self, a, b, w0, w1):
        """Tapered capsule from a to b (widths are full thickness in local units)."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = hypot(dx, dy) or 1e-6
        nx, ny = -dy / n, dx / n
        self.poly(
            [
                (a[0] + nx * w0 / 2, a[1] + ny * w0 / 2),
                (b[0] + nx * w1 / 2, b[1] + ny * w1 / 2),
                (b[0] - nx * w1 / 2, b[1] - ny * w1 / 2),
                (a[0] - nx * w0 / 2, a[1] - ny * w0 / 2),
            ]
        )
        self.circle(a, w0 / 2)
        self.circle(b, w1 / 2)


def _foot(pen, ankle, shin_angle, pitch, w):
    a = radians(pitch)
    toe = (ankle[0] + P["foot"] * cos(a), ankle[1] - 0.018 + P["foot"] * sin(a) * 0.6)
    heel = (ankle[0] - 0.022, ankle[1] - 0.02)
    pen.poly([heel, (ankle[0] - 0.012, ankle[1] + 0.012), (ankle[0] + 0.02, ankle[1] + 0.004), toe, (toe[0] - 0.004, toe[1] - 0.012), (heel[0], heel[1] - 0.012)])


def _headgear(pen, head, ang, kind):
    r = P["head"]
    up = (sin(radians(ang)), cos(radians(ang)))
    fw = (cos(radians(ang)), -sin(radians(ang)))

    def at(u, f):
        return (head[0] + up[0] * u + fw[0] * f, head[1] + up[1] * u + fw[1] * f)

    if kind == "skullcap":  # peci: flat-topped, slightly tapered cap
        pen.poly([at(0.35 * r, -1.02 * r), at(1.32 * r, -0.92 * r), at(1.32 * r, 0.9 * r), at(0.35 * r, 1.0 * r)])
    elif kind == "conical_hat":
        pen.poly([at(0.25 * r, -2.6 * r), at(1.9 * r, 0), at(0.25 * r, 2.6 * r)])
    elif kind == "knotted_bun":
        pen.circle(at(0.45 * r, -1.0 * r), 0.42 * r)
    elif kind == "ponytail":
        pen.limb(at(0.3 * r, -0.9 * r), at(-1.6 * r, -1.6 * r), 0.5 * r, 0.25 * r)
    elif kind == "long_hair":
        pen.poly([at(0.9 * r, -0.2 * r), at(0.6 * r, -1.15 * r), at(-3.2 * r, -1.25 * r), at(-3.4 * r, -0.4 * r), at(-0.5 * r, -0.5 * r)])
    elif kind == "folded_turban":
        pen.ellipse(at(0.55 * r, 0), 1.15 * r, 0.75 * r)
    elif kind == "headscarf":
        pen.poly([at(1.15 * r, -0.2 * r), at(0.9 * r, 0.95 * r), at(-1.4 * r, 1.25 * r), at(-2.4 * r, 0.6 * r), at(-1.6 * r, -1.3 * r), at(0.2 * r, -1.15 * r)])


def draw_human(pen, j, person):
    from .character_design import parts, profile_anchors
    ratios=person.get("design",{}).get("proportions",{})
    anchors=profile_anchors(j,carry_index) if person.get("design") else {}
    parts(pen,person,"profile","under",anchors)
    w = BUILDS.get(person.get("build", "adult"), BUILDS["adult"])["width"]
    lw = P["limb"] * w * ratios.get("limb_width",1.)
    outfit = person.get("outfit", "wrap_shirt")
    # far limbs first (same colour: silhouette reads by shape only)
    for k in (1, 0):
        knee, ankle = j["legs"][k]
        pen.limb(j["hip"], knee, lw * 1.25, lw * 0.95)
        pen.limb(knee, ankle, lw * 0.95, lw * 0.62)
        _foot(pen, ankle, 0, j["feet"][k], lw)
    # torso: tapered quad hip -> shoulder with chest
    hip, sh, lean = j["hip"], j["shoulder"], radians(j["lean"])
    fw = (cos(lean), -sin(lean))
    tw_h, tw_s = 0.105 * w * ratios.get("hip_width",1.), 0.118 * w * ratios.get("shoulder_width",1.)
    up = (sin(lean), cos(lean))

    torso=P["torso"]-(P["thigh"]+P["shin"])*(ratios.get("leg_length",1.)-1.)
    def tp(along, side):
        return (hip[0] + up[0] * along * torso + fw[0] * side, hip[1] + up[1] * along * torso + fw[1] * side)

    pen.poly(
        [
            tp(-0.06, -tw_h * 0.5), tp(-0.06, tw_h * 0.45), tp(0.35, tw_h * 0.4),
            tp(0.7, tw_s * 0.5), tp(0.9, tw_s * 0.42), tp(1.0, 0.02), tp(1.0, -0.035),
            tp(0.9, -tw_s * 0.52), tp(0.5, -tw_h * 0.48),
        ]
    )
    pen.circle(tp(0.88, -0.005), tw_s * 0.42)
    pen.limb(j["neck"], (j["head"][0], j["head"][1] - P["head"] * 0.5), 0.045, 0.045)
    pen.ellipse(j["head"], P["head"] * 0.92 * ratios.get("head_width",1.), P["head"])
    # nose hint keeps the profile readable without internal detail
    ha = radians(j["head_angle"])
    nose = (j["head"][0] + P["head"] * 1.02 * ratios.get("head_width",1.) * cos(ha), j["head"][1] - P["head"] * 0.05)
    pen.circle(nose, P["head"] * 0.2)
    if outfit in ("wrap_sash", "long_robe", "cloak"):
        (k0, a0), (k1, a1) = j["legs"]
        hem = 0.5 if outfit == "wrap_sash" else 0.92
        pts = [
            (hip[0] - 0.06 * w, hip[1] + 0.02),
            (hip[0] + 0.06 * w, hip[1] + 0.02),
        ]
        low = []
        for knee, ankle in ((k0, a0), (k1, a1)):
            tx = knee[0] + (ankle[0] - knee[0]) * (hem - 0.5) * 2 if hem > 0.5 else knee[0]
            ty = knee[1] + (ankle[1] - knee[1]) * (hem - 0.5) * 2 if hem > 0.5 else knee[1]
            low.append((tx, ty))
        lo = sorted(low)
        pen.poly(pts[:1] + [(lo[0][0] - 0.035, lo[0][1] - 0.02), (lo[-1][0] + 0.035, lo[-1][1] - 0.02)] + pts[1:])
    for k in (0, 1):
        elbow, wrist = j["arms"][k]
        pen.limb(sh, elbow, lw * 0.95, lw * 0.75)
        pen.limb(elbow, wrist, lw * 0.75, lw * 0.55)
        pen.circle(wrist, P["hand"] * 0.62)
    _headgear(pen, j["head"], j["head_angle"], person.get("headgear", "short_hair"))
    prop = person.get("prop", "none")
    if prop == "cane":
        wr = j["arms"][0][1]
        pen.limb(wr, (wr[0] + 0.05, 0.0), 0.016, 0.016)
    elif prop == "broom":
        wr = j["arms"][0][1]
        end = (wr[0] + 0.25, 0.02)
        pen.limb((wr[0] - 0.12, wr[1] + 0.1), end, 0.014, 0.014)
        pen.poly([(end[0] - 0.02, end[1] + 0.06), (end[0] + 0.1, -0.0), (end[0] - 0.08, -0.0)])
    elif prop == "lantern":
        wr = j["arms"][0][1]
        pen.limb(wr, (wr[0], wr[1] - 0.04), 0.008, 0.008)
        pen.poly([(wr[0] - 0.025, wr[1] - 0.04), (wr[0] + 0.025, wr[1] - 0.04), (wr[0] + 0.02, wr[1] - 0.11), (wr[0] - 0.02, wr[1] - 0.11)])

    parts(pen,person,"profile","over",anchors)

def draw_shroud(pen, t, person, strength=1.0):
    """Veiled seated figure (a sarong pulled over the head, sitting on a stump).

    A hooded dome, a narrow neck line, a long veil flaring to a soft hem around the
    lap with hands peeking out in front, a sarong below and knees/feet spreading on
    the ground. Motion is limited to a slow breathing swell and sway (eased sine).
    """
    br = sin(2 * pi * t / 4.2) * 0.008 * strength
    sw = sin(2 * pi * t / 6.5) * 0.006 * strength
    top = 1.0 + br
    dome = []
    for i in range(0, 181, 10):
        a = radians(i)
        dome.append((sw - 0.088 * cos(a), top - 0.095 + 0.095 * sin(a)))
    pen.poly([(sw - 0.09, top - 0.11)] + dome + [(sw + 0.09, top - 0.11)])
    veil = [
        (sw - 0.09, top - 0.11), (sw - 0.1, top - 0.2), (-0.135, 0.68), (-0.168, 0.52), (-0.172, 0.44),
        (0.172, 0.44), (0.168, 0.52), (0.135, 0.68), (sw + 0.1, top - 0.2), (sw + 0.09, top - 0.11),
    ]
    pen.poly(veil)
    for i in range(7):  # soft scalloped hem
        pen.ellipse((-0.15 + i * 0.05, 0.44), 0.03, 0.022)
    # hands resting on the knees, just in front of the veil
    pen.ellipse((0.172, 0.47), 0.026, 0.02)
    # sarong under the veil, kneeling legs spreading to the ground
    pen.poly([(-0.15, 0.45), (0.15, 0.45), (0.17, 0.05), (-0.17, 0.05)])
    pen.poly([(-0.17, 0.07), (-0.26, 0.0), (-0.14, 0.0)])
    pen.poly([(0.17, 0.07), (0.26, 0.0), (0.14, 0.0)])
    pen.poly([(-0.21, 0.02), (0.21, 0.02), (0.21, 0.0), (-0.21, 0.0)])


def _pattern(img, pen_box, pattern, color, alpha=30):
    """Very low-contrast woven grid inside the silhouette (only for 'plaid' cloth)."""
    if pattern != "plaid":
        return img
    w, h = img.size
    grid = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(grid)
    step = max(4, round(min(w, h) / 20))
    rgb = ImageColor.getrgb(color)
    for x in range(0, w, step):
        g.line((x, 0, x, h), fill=rgb + (alpha,), width=max(1, step // 7))
    for y in range(0, h, step):
        g.line((0, y, w, y), fill=rgb + (alpha,), width=max(1, step // 7))
    mask = img.getchannel("A")
    grid.putalpha(Image.fromarray(__import__("numpy").minimum(__import__("numpy").asarray(grid.getchannel("A")), __import__("numpy").asarray(mask))))
    img.alpha_composite(grid)
    return img


def draw_bicycle(pen, crank, wheel_angle):
    """Bicycle as a true silhouette: rims, frame tubes, crank arm."""
    R = 0.17
    rear, front = (-0.34, R), (0.33, R)
    bb = (-0.02, 0.15)
    seat = (-0.13, 0.55)
    head = (0.25, 0.52)
    for c in (rear, front):
        for rr, val in ((R, pen.fill), (R - 0.018, (0, 0, 0, 0))):
            x, y = pen.pt(c)
            pen.d.ellipse((x - rr * pen.s, y - rr * pen.s, x + rr * pen.s, y + rr * pen.s), fill=val)
        pen.circle(c, 0.018)
        for k in range(3):  # a few thin spokes so the wheels visibly turn
            a = radians(wheel_angle + k * 60)
            pen.limb((c[0] - R * 0.9 * cos(a), c[1] - R * 0.9 * sin(a)), (c[0] + R * 0.9 * cos(a), c[1] + R * 0.9 * sin(a)), 0.005, 0.005)
    tube = 0.016
    for a, b in ((rear, bb), (bb, seat), (rear, seat), (seat, head), (bb, head), (head, front)):
        pen.limb(a, b, tube, tube)
    pen.limb(seat, (seat[0] - 0.03, seat[1] + 0.05), 0.014, 0.014)
    pen.poly([(seat[0] - 0.09, seat[1] + 0.06), (seat[0] + 0.05, seat[1] + 0.065), (seat[0] + 0.04, seat[1] + 0.045), (seat[0] - 0.08, seat[1] + 0.045)])
    bar = (head[0] - 0.03, head[1] + 0.12)
    pen.limb(head, bar, 0.016, 0.016)
    pen.limb(bar, (bar[0] - 0.08, bar[1] + 0.01), 0.014, 0.014)
    a = radians(crank)
    pedal = (bb[0] + 0.07 * cos(a), bb[1] + 0.07 * sin(a))
    pen.limb(bb, pedal, 0.014, 0.014)
    return dict(bb=bb, seat=seat, bar=(bar[0] - 0.07, bar[1] + 0.01), R=R)


def bicycle_rider_skeleton(crank):
    """Rider legs follow the pedals via 2-bone IK; torso leans to the handlebar."""
    bb = (-0.02, 0.15)
    hip = (-0.13, 0.64)
    pose = neutral()
    legs = []
    feet = []
    for k in (0, 1):
        a = radians(crank + k * 180)
        pedal = (bb[0] + 0.07 * cos(a), bb[1] + 0.07 * sin(a))
        target = (pedal[0] - 0.01, pedal[1] + P["ankle"])
        thigh, shin = two_bone_ik(hip, target, P["thigh"], P["shin"], bend_forward=True)
        legs.append((thigh, shin))
        feet.append(-6)
    pose.update(legs=legs, lean=27, head=-16, hip_y=hip[1], feet=feet)
    pose["arms"] = [(62, 82), (58, 78)]
    j = skeleton(pose)
    # shift so the hip sits on the saddle
    return j, hip


def draw_end_on(pen,j,person,view,projected=None):
    """A distinct flat, two-shoulder puppet for front/rear beats (no facial detail)."""
    from .character_design import parts
    ratios=person.get("design",{}).get("proportions",{})
    width=BUILDS.get(person.get("build","adult"),BUILDS["adult"])["width"]
    hip,sh=j["hip"],j["shoulder"]
    rear=view=="rear"
    lw=P["limb"]*width*ratios.get("limb_width",1.)
    shoulder_w=.114*width*ratios.get("shoulder_width",1.)
    pelvis_w=.078*width*ratios.get("hip_width",1.)
    bend=.18 if rear else .24
    cx=sh[0]*.23
    hands=[]
    arms=[]
    head=(j["head"][0]*.30,j["head"][1])
    anchors={"head":(head,0),"hip":(hip,0),"shoulder":((cx,sh[1]),0)}
    for i,sign in enumerate((-1,1)):
        elbow,wrist=j["arms"][i]
        side=sign*shoulder_w
        coeff=-.26 if rear else .53
        arm=(cx+side,sh[1])
        e=(cx+side+elbow[0]*coeff,elbow[1])
        w=(cx+side+wrist[0]*coeff,wrist[1]+(.018 if rear else 0))
        arms.append((arm,e,w))
        hands.append(w)
    for side in ("left","right"):
        _,e,w=arms[carry_index(view,side)]
        anchors[side+"_hand"]=(w,atan2(w[0]-e[0],e[1]-w[1]))
    parts(pen,person,view,"under",anchors)
    feet=[]
    for i,sign in enumerate((-1,1)):
        knee,ankle=j["legs"][i]
        thigh=(sign*pelvis_w*.65,hip[1])
        kk=(sign*pelvis_w+knee[0]*bend,knee[1])
        aa=(sign*pelvis_w+ankle[0]*bend,ankle[1])
        if projected:
            fx,fy=projected[i]
            aa=(fx,fy+.039)
            kk=(thigh[0]*.55+fx*.45,(thigh[1]+aa[1])*.51)
        feet.append(aa)
        pen.limb(thigh,kk,lw*1.13,lw*.82)
        pen.limb(kk,aa,lw*.82,lw*.61)
        pen.ellipse((aa[0],aa[1]-.017 if projected else max(.018,aa[1]-.019)),lw*(.66 if rear else .94),.022 if projected else .024)
    cx=sh[0]*.23
    p=[(-pelvis_w,hip[1]-.025),(pelvis_w,hip[1]-.025),(cx+shoulder_w,sh[1]-.025),
       (cx+shoulder_w*.8,sh[1]+.03),(cx-shoulder_w*.8,sh[1]+.03),(cx-shoulder_w,sh[1]-.025)]
    pen.poly(p)
    outfit=person.get("outfit","wrap_shirt")
    if outfit in ("wrap_sash","long_robe","cloak"):
        hem=min(f[1] for f in feet) + (.18 if outfit=="wrap_sash" else .042)
        spread=pelvis_w*(1.42 if rear else 1.18)
        pen.poly([(-pelvis_w,hip[1]),(pelvis_w,hip[1]),(spread,hem),(-spread,hem)])
    for arm,elbow,wrist in arms:
        pen.limb(arm,elbow,lw*.92,lw*.71)
        pen.limb(elbow,wrist,lw*.71,lw*.51)
        pen.circle(wrist,P["hand"]*.58)
    r=P["head"]
    pen.limb((cx,j["neck"][1]),(head[0],head[1]-r*.59),.041,.039)
    pen.ellipse(head,r*(1.04 if rear else .96)*ratios.get("head_width",1.),r)
    gear=person.get("headgear","short_hair")
    if gear=="headscarf":
        top=(head[0],head[1]+r*.89)
        half=r*(1.37 if rear else 1.12)
        low=sh[1]-(.12 if rear else .034)
        pen.poly([top,(head[0]+half,head[1]-.36*r),(cx+half*.74,low),
                  (cx-half*.74,low),(head[0]-half,head[1]-.36*r)])
    elif gear=="ponytail" and rear:
        pen.limb((head[0]+r*.58,head[1]),(cx+shoulder_w*.72,sh[1]-.11),r*.49,r*.27)
    elif gear=="knotted_bun" and rear:
        pen.circle((head[0],head[1]+r*.84),r*.48)
    elif gear not in ("knotted_bun","ponytail","long_hair"):
        _headgear(pen,head,0,gear)
    parts(pen,person,view,"over",anchors)
    return hands


def carry_index(view, hand, facing=1):
    if view=="front":
        return 0 if hand=="right" else 1
    if view=="rear":
        return 1 if hand=="right" else 0
    return 0 if hand=="right" else 1


def draw_bucket(draw, center, scale, light=1.):
    """Outlined handle passes through the very same wrist used by the puppet."""
    def metal(rgba):
        return tuple(round(v*light) for v in rgba[:3])+(rgba[3],)
    x,y=center
    w=.079*scale
    h=.143*scale
    top=y+.053*scale
    draw.arc((x-w,y-.004*scale,x+w,top+.052*scale),180,360,fill=metal((191,169,135,255)),
             width=max(1,round(scale*.008)))
    draw.polygon([(x-w,top),(x+w,top),(x+w*.72,top+h),(x-w*.72,top+h)],
                 fill=metal((142,129,105,255)))
    draw.ellipse((x-w,top-.010*scale,x+w,top+.019*scale),
                 fill=metal((94,77,56,255)),outline=metal((193,172,138,255)),width=max(1,round(scale*.006)))


def figure_image(person, action, t, height_px, facing=1, phase=None, color="#170F0A", extra=None, strength=1.0):
    """Render one character at the given on-screen height. Returns (RGBA, (anchor_x, anchor_y)).

    The anchor is the ground point below the hip (or between the bike wheels).
    """
    extra = extra or {}
    from .spirit_stage import KINDS, sprite
    if person.get("kind") in KINDS:
        return sprite(person,height_px,extra.get("view","profile"),facing,t,
                      extra.get("spirit_state",{}))
    build = person.get("build", "adult")
    scale_h = 1. if person.get("design") else BUILDS.get(build, BUILDS["adult"])["height"]
    s = height_px * scale_h * SS
    W = int(s * (2.1 if person.get("design") else 1.5)) + 8
    Hh = int(s * (1.70 if person.get("design") else 1.25)) + 8
    ox, oy = W / 2, Hh - 4 - s * (0.31 if person.get("design") else 0.03)
    img = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fill = ImageColor.getrgb(color) + (255,)
    pen = Pen(d, ox, oy, s, facing, fill)
    kind = person.get("kind", "human")
    carry=None
    if kind != "human":
        draw_shroud(pen, t, person, strength)
    elif action in ("bike", "cycle", "ride"):
        crank = extra.get("crank", -360 * t / 1.25)
        wheel = extra.get("wheel", crank * 2.2)
        draw_bicycle(pen, crank + 180, wheel)  # far crank behind
        j, _ = bicycle_rider_skeleton(crank)
        draw_human(pen, j, dict(person, prop="none"))
        draw_bicycle(pen, crank, wheel)
    elif action == "bike_push":
        wheel = extra.get("wheel", 0)
        bike = Pen(d, ox + 0.5 * s * facing, oy, s * 0.95, facing, fill)
        draw_bicycle(bike, 90, wheel)
        p = pose_at("walk", t, phase, strength)
        p["arms"] = [(55, 70), (50, 66)]
        draw_human(pen, skeleton(p, build), dict(person, prop="none"))
    else:
        j = skeleton(extra.get("authored_pose") or pose_at(action, t, phase, strength), build, person.get("design"))
        view=extra.get("view","profile")
        projected=extra.get("projected_feet")
        if view in ("front","rear"):
            hands=draw_end_on(pen,j,person,view,sorted(projected) if projected else None)
        else:
            if projected:
                hip=j["hip"]
                j["legs"]=[((hip[0]*.42+x*.58+.036,(hip[1]+y+P["ankle"])*.51),(x,y+P["ankle"]))
                           for x,y in projected]
            draw_human(pen,j,person)
            hands=[wrist for _,wrist in j["arms"]]
        if extra.get("bucket"):
            carry=pen.pt(hands[carry_index(view,extra["bucket"],facing)])
    # Anti-alias only the coverage mask, then fill one flat colour: a true silhouette
    # with no outline, rim light or internal shading (resampling never tints it).
    mask = img.getchannel("A").resize((max(1, W // SS), max(1, Hh // SS)), Image.Resampling.LANCZOS)
    small = Image.new("RGBA", mask.size, fill)
    small.putalpha(mask)
    if carry:
        bucket=Image.new("RGBA",img.size)
        draw_bucket(ImageDraw.Draw(bucket),carry,s,extra.get("bucket_light",1.))
        small.alpha_composite(bucket.resize(small.size,Image.Resampling.LANCZOS))
    if kind != "human" and not extra.get("no_pattern"):
        small = _pattern(small, None, person.get("pattern", "plain"), "#5A4030")
    return small, (ox / SS, oy / SS)
