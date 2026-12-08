from pathlib import Path
import math
import yaml

ROOT = Path(__file__).resolve().parent

log_file = ROOT / "results/A-M2_first_plan.log"

text = log_file.read_text()

if "Goal finished with status: SUCCEEDED" not in text:
    raise RuntimeError("Planning action did not succeed")

result_text = text.split("Result:", 1)[1]
result_text = result_text.split(
    "Goal finished with status:", 1
)[0]

import textwrap

result = yaml.safe_load(
    textwrap.dedent(result_text).strip()
)

assert result["error_code"] == 0

poses = result["path"]["poses"]

points = [
    (
        p["pose"]["position"]["x"],
        p["pose"]["position"]["y"],
    )
    for p in poses
]

assert len(points) >= 2

length = sum(
    math.dist(a, b)
    for a, b in zip(points, points[1:])
)

direct = math.dist(points[0], points[-1])

# Obstacle boundaries in the current lab map
xmin, xmax = 2.0, 3.0
ymin, ymax = 1.0, 4.0

robot_radius = 0.15


def obstacle_distance(x, y):
    dx = max(xmin - x, 0.0, x - xmax)
    dy = max(ymin - y, 0.0, y - ymax)
    return math.hypot(dx, dy)


# Sample interpolated path segments every <= 1 cm
samples = []

for a, b in zip(points, points[1:]):
    n = max(1, math.ceil(math.dist(a, b) / 0.01))

    for i in range(n + 1):
        t = i / n

        samples.append((
            a[0] + t * (b[0] - a[0]),
            a[1] + t * (b[1] - a[1]),
        ))

clearance = min(
    obstacle_distance(x, y)
    for x, y in samples
)

# Outer walls occupy 0.10 m inside map boundary
wall_clearance = min(
    min(x + 0.9, 5.9 - x,
        y + 0.9, 5.9 - y)
    for x, y in samples
)

minimum = min(clearance, wall_clearance)

# Conservative margin for segment sampling
safe = minimum >= robot_radius + 0.005

planning = result["planning_time"]

planning_ms = (
    planning["sec"] * 1000
    + planning["nanosec"] / 1e6
)

print("=== RoboYard Path Analysis ===")

print(f"Frame: {result['path']['header']['frame_id']}")
print(f"Path points: {len(points)}")
print(f"Start: {points[0]}")
print(f"Goal: {points[-1]}")

print(f"Direct distance: {direct:.4f} m")
print(f"Planned distance: {length:.4f} m")
print(f"Detour ratio: {length / direct:.4f}")
print(f"Planning time: {planning_ms:.4f} ms")

print(f"Obstacle clearance: {clearance:.4f} m")
print(f"Wall clearance: {wall_clearance:.4f} m")
print(f"Robot radius: {robot_radius:.4f} m")
print(f"Robot edge clearance: {minimum-robot_radius:.4f} m")

print("Sampled path clearance:",
      "PASS" if safe else "FAIL")

# Export path coordinates
csv_file = ROOT / "results/A-M2_first_path.csv"

with csv_file.open("w") as f:
    f.write("x,y\n")

    for x, y in points:
        f.write(f"{x:.8f},{y:.8f}\n")

print(f"CSV saved: {csv_file}")

# Generate SVG for browser visualization
def sx(x):
    return 40 + (x + 1) * 100

def sy(y):
    return 740 - (y + 1) * 100

polyline = " ".join(
    f"{sx(x):.2f},{sy(y):.2f}"
    for x, y in points
)

svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" '
    'width="820" height="820" viewBox="0 0 820 820">',
    '<rect width="820" height="820" fill="white"/>',
    '<rect x="40" y="40" width="700" height="700" '
    'fill="#f8fafc" stroke="#334155" stroke-width="2"/>',
]

for i in range(8):
    p = 40 + i * 100

    svg.append(
        f'<path d="M{p} 40 V740 M40 {p} H740" '
        'stroke="#cbd5e1" stroke-width="1"/>'
    )

    svg.append(
        f'<text x="{p}" y="765" text-anchor="middle" '
        f'font-size="13">{i-1}</text>'
    )

    svg.append(
        f'<text x="25" y="{p+5}" text-anchor="middle" '
        f'font-size="13">{6-i}</text>'
    )

# Occupied outer wall
svg.append(
    '<rect x="45" y="45" width="690" height="690" '
    'fill="none" stroke="#334155" stroke-width="10"/>'
)

# Occupied obstacle
svg.append(
    '<rect x="340" y="240" width="100" height="300" '
    'fill="#64748b"/>'
)

# Robot radius exclusion region
svg.append(
    '<rect x="340" y="240" width="100" height="300" '
    'fill="none" stroke="#f59e0b" stroke-width="30" '
    'stroke-opacity="0.22" stroke-linejoin="round"/>'
)

# Direct line
svg.append(
    f'<line x1="{sx(points[0][0])}" '
    f'y1="{sy(points[0][1])}" '
    f'x2="{sx(points[-1][0])}" '
    f'y2="{sy(points[-1][1])}" '
    'stroke="#dc2626" stroke-dasharray="6 6"/>'
)

# Actual planned path
svg.append(
    f'<polyline points="{polyline}" '
    'fill="none" stroke="#059669" '
    'stroke-width="3" stroke-linejoin="round"/>'
)

for point, color, label in [
    (points[0], "#2563eb", "Start"),
    (points[-1], "#059669", "Goal"),
]:
    x, y = sx(point[0]), sy(point[1])

    svg.append(
        f'<circle cx="{x}" cy="{y}" r="7" '
        f'fill="{color}"/>'
    )

    svg.append(
        f'<text x="{x+10}" y="{y-10}" '
        f'font-size="14" fill="{color}">{label}</text>'
    )

svg.append(
    f'<text x="40" y="795" font-size="15">'
    f'NavFn A* | Length: {length:.3f} m | '
    f'Clearance: {minimum:.3f} m</text>'
)

svg.append("</svg>")

svg_file = ROOT / "results/A-M2_first_path.svg"

svg_file.write_text("\n".join(svg))

print(f"SVG saved: {svg_file}")

if not safe:
    raise SystemExit(1)
