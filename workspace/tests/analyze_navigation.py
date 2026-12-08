from pathlib import Path
import math
import csv
import re
import yaml

ROOT = Path(__file__).resolve().parent / "results"

GOAL_X = 5.0
GOAL_Y = 3.0
ROBOT_RADIUS = 0.15
XY_TOL = 0.10
YAW_TOL = 5.0


def read_yaml_log(filename, required):
    text = (ROOT / filename).read_text()
    records = []
    skipped = 0

    for block in re.split(r"(?m)^---\s*$", text):
        if not block.strip():
            continue

        try:
            data = yaml.safe_load(block)
        except yaml.YAMLError:
            skipped += 1
            continue

        if isinstance(data, dict) and required in data:
            records.append(data)
        else:
            skipped += 1

    print(f"{filename}: {len(records)} records, "
          f"{skipped} skipped")

    return records


def yaw_deg(q):
    return math.degrees(math.atan2(
        2.0 * (q["w"] * q["z"] +
               q["x"] * q["y"]),
        1.0 - 2.0 * (q["y"]**2 + q["z"]**2)
    ))


def goal_distance(x, y):
    return math.hypot(x - GOAL_X, y - GOAL_Y)


def obstacle_distance(x, y):
    dx = max(2.0 - x, 0.0, x - 3.0)
    dy = max(1.0 - y, 0.0, y - 4.0)
    return math.hypot(dx, dy)


def wall_distance(x, y):
    return min(
        x + 0.9, 5.9 - x,
        y + 0.9, 5.9 - y
    )


def point_segment_distance(p, a, b):
    dx = b[0] - a[0]
    dy = b[1] - a[1]

    length2 = dx*dx + dy*dy

    if length2 == 0:
        return math.dist(p, a)

    u = (
        (p[0]-a[0])*dx +
        (p[1]-a[1])*dy
    ) / length2

    u = max(0.0, min(1.0, u))

    nearest = (
        a[0] + u*dx,
        a[1] + u*dy
    )

    return math.dist(p, nearest)


# 1. Read planned path

with (ROOT / "A-M2_first_path.csv").open() as f:
    planned = [
        (float(r["x"]), float(r["y"]))
        for r in csv.DictReader(f)
    ]

if len(planned) < 2:
    raise RuntimeError("Insufficient planned path")


# 2. Read actual odometry

odom = read_yaml_log(
    "A-M2_first_odom.log", "header"
)

if len(odom) < 2:
    raise RuntimeError("Insufficient odometry")

rows = []

for msg in odom:
    stamp = msg["header"]["stamp"]

    ns = (
        stamp["sec"] * 1_000_000_000
        + stamp["nanosec"]
    )

    p = msg["pose"]["pose"]["position"]
    q = msg["pose"]["pose"]["orientation"]
    twist = msg["twist"]["twist"]

    rows.append({
        "ns": ns,
        "x": float(p["x"]),
        "y": float(p["y"]),
        "yaw": yaw_deg(q),
        "v": float(twist["linear"]["x"]),
        "w": float(twist["angular"]["z"]),
    })

rows.sort(key=lambda r: r["ns"])

rows = list({
    r["ns"]: r for r in rows
}.values())

t0 = rows[0]["ns"]

for r in rows:
    r["t"] = (r["ns"] - t0) / 1e9
    r["distance"] = goal_distance(r["x"], r["y"])

actual = [(r["x"], r["y"]) for r in rows]

moving = [
    i for i, r in enumerate(rows)
    if abs(r["v"]) > 0.001
    or abs(r["w"]) > 0.001
]

if not moving:
    raise RuntimeError("No motion recorded")

first = moving[0]
last = moving[-1]

duration = rows[last]["t"] - rows[first]["t"]

max_gap = max(
    b["t"] - a["t"]
    for a, b in zip(rows, rows[1:])
)


# 3. Read command velocity

commands = read_yaml_log(
    "A-M2_first_cmd_vel.log", "linear"
)

if not commands:
    raise RuntimeError("No velocity commands")


# 4. Path metrics

planned_length = sum(
    math.dist(a, b)
    for a, b in zip(planned, planned[1:])
)

actual_length = sum(
    math.dist(a, b)
    for a, b in zip(actual, actual[1:])
)

errors = [
    min(
        point_segment_distance(p, a, b)
        for a, b in zip(planned, planned[1:])
    )
    for p in actual
]

motion_errors = errors[first:last+1]

rmse = math.sqrt(
    sum(e*e for e in motion_errors)
    / len(motion_errors)
)

# Sample actual trajectory segments every <= 1 cm

samples = []

for a, b in zip(actual, actual[1:]):
    count = max(
        1, math.ceil(math.dist(a, b) / 0.01)
    )

    for i in range(count + 1):
        u = i / count

        samples.append((
            a[0] + u*(b[0]-a[0]),
            a[1] + u*(b[1]-a[1])
        ))

clearance = min(
    min(
        obstacle_distance(x, y),
        wall_distance(x, y)
    )
    for x, y in samples
)

edge_clearance = clearance - ROBOT_RADIUS

final = rows[-1]

position_error = final["distance"]
yaw_error = abs(final["yaw"])

nav_text = (
    ROOT / "A-M2_first_nav.log"
).read_text()

success = (
    "Goal finished with status: SUCCEEDED"
    in nav_text
)

recoveries = [
    int(n) for n in re.findall(
        r"number_of_recoveries:\s*(\d+)",
        nav_text
    )
]

max_recoveries = (
    max(recoveries) if recoveries else None
)

# 5. Print validation report

report = [
    "=== RoboYard Navigation Analysis ===",
    f"Action succeeded: {success}",
    f"Odometry samples: {len(rows)}",
    f"Velocity commands: {len(commands)}",
    f"Planned points: {len(planned)}",
    f"Planned distance: {planned_length:.4f} m",
    f"Actual distance: {actual_length:.4f} m",
    f"Motion duration: {duration:.3f} s",
    f"Maximum odom gap: {max_gap:.4f} s",
    f"Reference path RMSE: {rmse:.4f} m",
    f"Reference path max error: "
    f"{max(motion_errors):.4f} m",
    f"Minimum center clearance: {clearance:.4f} m",
    f"Minimum robot edge clearance: "
    f"{edge_clearance:.4f} m",
    f"Final X: {final['x']:.6f} m",
    f"Final Y: {final['y']:.6f} m",
    f"Final yaw: {final['yaw']:.4f} deg",
    f"Position error: {position_error:.4f} m",
    f"Yaw error: {yaw_error:.4f} deg",
    f"Final linear velocity: {final['v']:.6f} m/s",
    f"Final angular velocity: {final['w']:.6f} rad/s",
    f"Max actual |v|: "
    f"{max(abs(r['v']) for r in rows):.4f} m/s",
    f"Max actual |w|: "
    f"{max(abs(r['w']) for r in rows):.4f} rad/s",
    f"Max command |v|: "
    f"{max(abs(c['linear']['x']) for c in commands):.4f}",
    f"Max command |w|: "
    f"{max(abs(c['angular']['z']) for c in commands):.4f}",
    f"Recoveries: {max_recoveries}",
]

checks = {
    "Action": success,
    "Position": position_error <= XY_TOL,
    "Yaw": yaw_error <= YAW_TOL,
    "Stopped": (
        abs(final["v"]) <= 0.001
        and abs(final["w"]) <= 0.001
    ),
    "Sampled clearance": edge_clearance >= 0.005,
    "Odometry continuity": max_gap <= 0.15,
}

for name, passed in checks.items():
    report.append(
        f"{name}: {'PASS' if passed else 'FAIL'}"
    )

report.append(
    "OVERALL: " +
    ("PASS" if all(checks.values()) else "FAIL")
)

print("\n".join(report))

(ROOT / "A-M2_navigation_analysis.txt").write_text(
    "\n".join(report) + "\n"
)


# 6. Export odometry time series

with (ROOT / "A-M2_actual_trajectory.csv").open("w") as f:
    writer = csv.writer(f)

    writer.writerow([
        "time_s", "x_m", "y_m",
        "yaw_deg", "linear_mps",
        "angular_rps", "goal_distance_m",
        "reference_path_error_m"
    ])

    for r, e in zip(rows, errors):
        writer.writerow([
            r["t"], r["x"], r["y"],
            r["yaw"], r["v"], r["w"],
            r["distance"], e
        ])


# 7. Generate SVG dashboard

svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" '
    'width="1400" height="950" '
    'viewBox="0 0 1400 950">',
    '<rect width="1400" height="950" fill="white"/>',
]


def label(x, y, text, size=15, color="#334155"):
    svg.append(
        f'<text x="{x}" y="{y}" font-size="{size}" '
        f'font-family="sans-serif" fill="{color}">'
        f'{text}</text>'
    )


def rect(x, y, w, h, fill, stroke="none"):
    svg.append(
        f'<rect x="{x}" y="{y}" width="{w}" '
        f'height="{h}" fill="{fill}" '
        f'stroke="{stroke}"/>'
    )


def line(x1, y1, x2, y2, color, width=1):
    svg.append(
        f'<line x1="{x1}" y1="{y1}" '
        f'x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"/>'
    )


def poly(points, color, width=2):
    coords = " ".join(
        f"{x:.2f},{y:.2f}" for x, y in points
    )

    svg.append(
        f'<polyline points="{coords}" '
        f'fill="none" stroke="{color}" '
        f'stroke-width="{width}" '
        'stroke-linejoin="round"/>'
    )


label(35, 38, "RoboYard Navigation Analysis", 26)

# Map panel

mx, my, scale = 55, 85, 90

def sx(x):
    return mx + (x+1)*scale

def sy(y):
    return my + (6-y)*scale

label(55, 72, "A. Planned vs Actual Path", 20)

rect(mx, my, 630, 630, "#f8fafc", "#334155")

for i in range(8):
    p = i*scale

    line(mx+p, my, mx+p, my+630, "#dbe4ee")
    line(mx, my+p, mx+630, my+p, "#dbe4ee")

    label(mx+p-5, my+650, str(i-1), 12)
    label(mx-25, my+p+5, str(6-i), 12)

# Map outer walls and obstacle

rect(mx, my, 630, 9, "#334155")
rect(mx, my+621, 630, 9, "#334155")
rect(mx, my, 9, 630, "#334155")
rect(mx+621, my, 9, 630, "#334155")

rect(sx(2), sy(4), 90, 270, "#64748b")

poly(
    [(sx(x), sy(y)) for x, y in planned],
    "#059669", 3
)

poly(
    [(sx(x), sy(y)) for x, y in actual],
    "#2563eb", 2.5
)

line(55, 770, 95, 770, "#059669", 3)
label(105, 775, "Initial planned path")

line(320, 770, 360, 770, "#2563eb", 3)
label(370, 775, "Actual odometry")

label(55, 810, f"Planned: {planned_length:.3f} m")
label(55, 835, f"Actual: {actual_length:.3f} m")
label(55, 860, f"Edge clearance: {edge_clearance:.3f} m")
label(55, 885, f"Reference path RMSE: {rmse:.3f} m")


# Time series panels

def chart(x, y, w, h, key, title, unit, color):
    label(x, y-12, title, 18)

    rect(x, y, w, h, "#f8fafc", "#cbd5e1")

    values = [r[key] for r in rows]

    low = min(0.0, min(values))
    high = max(0.0, max(values))

    if high-low < 1e-9:
        high = low+1.0

    tmax = max(rows[-1]["t"], 1e-6)

    for i in range(5):
        fraction = i/4

        py = y + fraction*h
        value = high-fraction*(high-low)

        line(x, py, x+w, py, "#dbe4ee")
        label(x-52, py+4, f"{value:.2f}", 11)

        px = x + fraction*w

        line(px, y, px, y+h, "#dbe4ee")
        label(px-8, y+h+16, f"{fraction*tmax:.1f}", 11)

    points = [
        (
            x + r["t"]/tmax*w,
            y + (high-r[key])/(high-low)*h
        )
        for r in rows
    ]

    poly(points, color, 2)

    label(x+w-65, y-12, unit, 12)
    label(x+w-50, y+h+30, "time (s)", 11)


chart(
    795, 85, 550, 140,
    "v", "B. Linear Velocity", "m/s", "#2563eb"
)

chart(
    795, 295, 550, 140,
    "w", "C. Angular Velocity", "rad/s", "#d97706"
)

chart(
    795, 505, 550, 140,
    "yaw", "D. Robot Yaw", "deg", "#7c3aed"
)

chart(
    795, 715, 550, 140,
    "distance", "E. Goal Distance", "m", "#059669"
)

svg.append("</svg>")

(ROOT / "A-M2_navigation_dashboard.svg").write_text(
    "\n".join(svg)
)

print("Saved trajectory CSV, analysis TXT and SVG.")

if not all(checks.values()):
    raise SystemExit(1)
