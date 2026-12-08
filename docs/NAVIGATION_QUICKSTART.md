# RoboYard Navigation Quick Start

Release: v0.3.0-nav

## Validated Platform

Mac ARM64 / OrbStack
Ubuntu 24.04 / ROS2 Jazzy / Nav2 1.3.14

Windows WSL2 validation is pending.

## 1. Build

From the repository root:

    docker compose build ros

    docker compose -f compose.yaml \
      -f compose.nav.yaml build nav

## 2. Terminal 0 - Host Management

Connect AC power on Mac.

    caffeinate -is

Keep the terminal running during experiments.

## 3. Terminal 1 - Robot Simulator

    docker compose -f compose.yaml \
      -f compose.nav.yaml run --rm \
      --name roboyard-simulator \
      ros python3 /workspace/src/robot_sim/simulator.py

## 4. Terminal 2 - Map Server

    docker compose -f compose.yaml \
      -f compose.nav.yaml run --rm \
      --name roboyard-map \
      nav ros2 run nav2_map_server map_server \
      --ros-args \
      -p yaml_filename:=/workspace/maps/lab_map.yaml \
      -p use_sim_time:=false

## 5. Terminal 3 - Ideal Localization

    docker compose -f compose.yaml \
      -f compose.nav.yaml run --rm \
      --name roboyard-localization \
      nav ros2 run tf2_ros static_transform_publisher \
      --x 0 --y 0 --z 0 \
      --roll 0 --pitch 0 --yaw 0 \
      --frame-id map --child-frame-id odom

## 6. Terminal 5 - Monitor

    docker compose -f compose.yaml \
      -f compose.nav.yaml run --rm \
      --name roboyard-nav-monitor nav bash

Inside the monitor container:

    ros2 lifecycle get /map_server
    ros2 lifecycle set /map_server configure
    ros2 lifecycle set /map_server activate
    ros2 lifecycle get /map_server

Configure only if unconfigured.
Activate only if inactive.

Verify TF:

    timeout 5s ros2 run tf2_ros tf2_echo map base_link

## 7. Terminal 4 - Navigation Stack

Start only after the map server is active.

    docker compose -f compose.yaml \
      -f compose.nav.yaml run --rm \
      --name roboyard-navigation \
      nav ros2 launch \
      /workspace/launch/navigation_sim.launch.py

Wait for all managed nodes to become active.

## 8. Validate Navigation

From Terminal 5:

    ros2 lifecycle get /planner_server
    ros2 lifecycle get /controller_server
    ros2 lifecycle get /bt_navigator
    ros2 lifecycle get /velocity_smoother

    ros2 topic info /cmd_vel -v

    ros2 action info /navigate_to_pose

## 9. Run Regression Test

The robot must start at the origin with zero yaw.

    set -o pipefail

    python3 -u /workspace/tests/test_navigation.py \
      2>&1 | tee \
      "/workspace/tests/results/A-M2_regression_$(date +%Y%m%d_%H%M%S).log"

Expected result:

    Passed: 10/10
    Executed: 10/10
    OVERALL: PASS

Every run produces a separate evidence directory.

## 10. Reset Experiment

Stop Terminal 4, then Terminal 1.

Restart Terminal 1, then Terminal 4.

Keep map server and ideal localization running.

## 11. Shutdown

Stop Terminal 4 first.

Stop Terminals 1, 2, 3 and 5.

Stop caffeinate in Terminal 0.

Do not stop unrelated containers from other projects.

## Safety and Scope

This is an ideal kinematic simulation.

Static-map navigation does not imply physical collision
avoidance or sensor-based localization.

Do not deploy this simulation-only launch on a physical
robot without independent safety mechanisms.
