from pathlib import Path

WIDTH = 140
HEIGHT = 140
RESOLUTION = 0.05
ORIGIN_X = -1.0
ORIGIN_Y = -1.0

output = Path(__file__).resolve().parent
pixels = bytearray()

for row in range(HEIGHT):
    for col in range(WIDTH):

        x = ORIGIN_X + (col + 0.5) * RESOLUTION
        y = ORIGIN_Y + (
            HEIGHT - row - 0.5
        ) * RESOLUTION

        wall = (
            col < 2 or col >= WIDTH - 2
            or row < 2 or row >= HEIGHT - 2
        )

        obstacle = (
            2.0 <= x < 3.0
            and 1.0 <= y < 4.0
        )

        pixels.append(
            0 if wall or obstacle else 254
        )

pgm = output / "lab_map.pgm"

with pgm.open("wb") as f:
    f.write(
        f"P5\n{WIDTH} {HEIGHT}\n255\n".encode()
    )
    f.write(pixels)

print(f"Created: {pgm}")
print(f"Map size: {WIDTH} x {HEIGHT}")
print(f"Resolution: {RESOLUTION} m/pixel")
print(f"Occupied cells: {pixels.count(0)}")
print(f"Free cells: {pixels.count(254)}")
