# A-M2 Navigation Validation Results

Date: 2026-12-08
Repository: roboyard-virtual-lab
Target release: v0.3.0-nav
Base release: v0.2.1-sim
Base commit: 9fe8b0c

## Environment

- Mac ARM64 / OrbStack
- Ubuntu 24.04.5 LTS
- ROS2 Jazzy
- Nav2 1.3.14
- Fast DDS
- ROS_DOMAIN_ID=42
- Docker image: roboyard-nav:0.3
- Image ID:
  sha256:cc1ba9381384843ff089fe2bcf16fdf67f336eb6da15f1845b3556e1ecd2ee0c

## Architecture

- Static OccupancyGrid: 140 x 140
- Resolution: 0.05 m
- Map size: 7 x 7 m
- Ideal map -> odom transform
- Dynamic odom -> base_link transform
- NavFn A* global planner
- Regulated Pure Pursuit controller
- Static and inflation costmap layers
- Velocity smoother
- Robot simulator unchanged from v0.2.1-sim

## First Autonomous Navigation

Start: (0, 0, 0 deg)
Goal: (5, 3, 0 deg)

- Action: SUCCEEDED
- Error code: 0
- Planned distance: 6.3317 m
- Actual distance: 6.1372 m
- Motion duration: 24.000 s
- Position error: 0.0891 m
- Yaw error: 4.0997 deg
- Reference path RMSE: 0.0580 m
- Maximum reference deviation: 0.1291 m
- Minimum robot edge clearance: 0.2108 m
- Maximum odometry gap: 0.0552 s
- Odometry samples: 1174
- Velocity commands: 484
- Recovery count: 0
- Final velocity: zero

Result: PASS

## Regression Test

Run 1: 20261208T150346_491550Z
- Passed: 7/10
- Executed: 8/10
- N03-3: odometry continuity failure
- Navigation, position, yaw and clearance passed
- Timing failure root cause unconfirmed

Run 2: 20261208T152312_452817Z
- Passed: 10/10
- Executed: 10/10
- N05: GOAL_OCCUPIED, ABORTED
- No valid path and no robot movement

Result: PASS

## Interface Compatibility

- /cmd_vel: geometry_msgs/msg/Twist
- /odom: nav_msgs/msg/Odometry
- /map: nav_msgs/msg/OccupancyGrid
- /navigate_to_pose: nav2_msgs/action/NavigateToPose
- map -> odom: ideal static transform
- odom -> base_link: simulator authority

No changes to the existing robot simulator.
No changes to the shared robot interface.

## Evidence

See workspace/tests/results/

- A-M2_environment.txt
- A-M2_REGRESSION_RESULTS.md
- A-M2_navigation_analysis.txt
- A-M2_navigation_dashboard.svg
- A-M2_first_plan.log
- A-M2_first_odom.log
- A-M2_first_cmd_vel.log
- A-M2_first_nav.log
- navigation_regression/

## Limitations

- Ideal localization only.
- Static map only.
- No LiDAR-based localization.
- No dynamic obstacle avoidance.
- No physical collision validation.
- Collision monitor excluded from simulation launch.
- Windows WSL2 not yet validated.
- Lifecycle and timing anomaly root causes unconfirmed.
- Package versions recorded but not pinned.
- Master Orchestrator acceptance pending.
