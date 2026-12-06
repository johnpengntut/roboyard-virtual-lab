# A-M1 Validation Results

Date: 2026-12-07
Environment: Mac ARM64 / OrbStack / ROS2 Jazzy
DDS baseline: 381572e (v0.1.0-dds)

| Test | Result | Evidence |
|---|---|---|
| Fast DDS | PASS | Cross-container pub/sub, 1 Hz |
| Cyclone DDS | PASS | Cross-container pub/sub, 1 Hz |
| RTPS | PASS | DATA, HEARTBEAT, ACKNACK |
| Simulator | PASS | Odometry 19.997 Hz |
| Linear motion | Functional PASS | x=1.179890, y=0 |
| Rotation | Functional PASS | yaw=105.26 deg |
| Arc motion | Functional PASS | x=0.377581, y=0.252639 |
| Watchdog | PASS | Auto-stop 1.052 s, v=0 |
| TF lookup | PASS | odom -> base_link |
| Static odom/TF | PASS | 100 matched, zero error |

## Evidence
workspace/captures/cyclonedds.pcap

## Pending
- Automated repeatable test scripts
- Controlled distance and angle accuracy
- Dynamic odometry/TF consistency
- Windows WSL2 validation
- Cross-vendor DDS interoperability

## Interface
cmd_vel: geometry_msgs/msg/Twist
odom: nav_msgs/msg/Odometry
tf: odom -> base_link

No shared interface changes.
