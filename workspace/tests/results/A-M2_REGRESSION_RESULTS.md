# A-M2 Navigation Regression Results

Environment: Mac ARM64 / OrbStack / ROS2 Jazzy

## Run 1

Run ID: 20261208T150346_491550Z

| Test | Result | Position (m) | Yaw (deg) |
|---|---|---:|---:|
| N01 | PASS | 0.0891 | 0.000 |
| N01R | PASS | 0.0927 | 3.186 |
| N02-1 | PASS | 0.0938 | 4.165 |
| N03-1 | PASS | 0.0934 | 4.130 |
| N02-2 | PASS | 0.0914 | 3.706 |
| N03-2 | PASS | 0.0931 | 4.176 |
| N02-3 | PASS | 0.0905 | 4.285 |
| N03-3 | FAIL | 0.0930 | 3.981 |

| Test | Clearance (m) | Odom gap (s) | Duration (s) |
|---|---:|---:|---:|
| N01 | 0.7500 | 0.0549 | 4.6661 |
| N01R | 0.6737 | 0.0550 | 13.5544 |
| N02-1 | 0.2068 | 0.0549 | 23.3342 |
| N03-1 | 0.2133 | 0.0550 | 29.2519 |
| N02-2 | 0.2074 | 0.0550 | 23.3555 |
| N03-2 | 0.2135 | 0.0551 | 29.2340 |
| N02-3 | 0.2065 | 0.0550 | 23.3533 |
| N03-3 | 0.2134 | 137.5718 | 29.8317 |

Passed: 7/10
Executed: 8/10

## Run 2

Run ID: 20261208T152312_452817Z

| Test | Result | Position (m) | Yaw (deg) |
|---|---|---:|---:|
| N01 | PASS | 0.0942 | 0.000 |
| N01R | PASS | 0.0960 | 1.553 |
| N02-1 | PASS | 0.0963 | 1.724 |
| N03-1 | PASS | 0.0964 | 2.465 |
| N02-2 | PASS | 0.0942 | 2.386 |
| N03-2 | PASS | 0.0926 | 2.674 |
| N02-3 | PASS | 0.0943 | 1.694 |
| N03-3 | PASS | 0.0955 | 2.615 |
| N04 | PASS | 0.0000 | 2.010 |
| N05 | PASS | - | - |

| Test | Clearance (m) | Odom gap (s) | Duration (s) |
|---|---:|---:|---:|
| N01 | 0.7500 | 0.0550 | 4.6552 |
| N01R | 0.6711 | 0.0541 | 13.4641 |
| N02-1 | 0.2046 | 0.0550 | 23.2529 |
| N03-1 | 0.1950 | 0.0611 | 29.1532 |
| N02-2 | 0.2044 | 0.0549 | 23.2541 |
| N03-2 | 0.1956 | 0.0636 | 29.1568 |
| N02-3 | 0.2041 | 0.0560 | 23.2543 |
| N03-3 | 0.2044 | 0.0762 | 29.1493 |
| N04 | 0.8009 | 0.0549 | 2.6437 |
| N05 | - | - | - |

Passed: 10/10
Executed: 10/10

## Limitations

- Static map and ideal localization only.
- Run 1 failed odometry continuity.
- Root cause of timing failure unconfirmed.
- No physical collision validation.
- Windows WSL2 not yet validated.
