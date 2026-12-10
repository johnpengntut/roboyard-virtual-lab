# RoboYard Teaching Mode (candidate v0.3.1-lab)

Base: 15a8209 / v0.3.0-nav. Simulation only. No Foxglove yet.
Requires the existing local images roboyard-ros:0.1 and roboyard-nav:0.3.
The integrated stack never rebuilds or pulls images. Keep the original T1–T5
manual mode and its docs/NAVIGATION_QUICKSTART.md unchanged.

## First use (Mac host)

1. Stop T4 first, then T1, T2, T3 and T5. Do not stop Phase 1B.
2. On AC power, keep `caffeinate -is` running in T0 while testing.
3. From the repository root: `./scripts/lab up`.
4. `./scripts/lab status` checks the live graph and lifecycle state.
5. `./scripts/lab shell` opens an interactive ROS CLI. `exit` leaves the shell.
6. `./scripts/lab test` runs the existing 10-case regression. Start from origin.
7. `./scripts/lab reset` stops and recreates this teaching stack before a new run.
8. `./scripts/lab down` stops navigation first and removes only this project's containers/network.

`./scripts/lab logs navigation` or `./scripts/lab logs map` shows recent logs.
The CLI returns nonzero on failed readiness or regression; inspect logs before retrying.
A failed readiness check stops navigation but retains other containers for diagnosis.
Do not run manual mode at the same time or send concurrent navigation goals.
This is startup readiness, not continuous runtime health supervision or physical safety.
The probe does not publish velocity, change lifecycle state, or send action goals.
Map lifecycle is managed by a separate map manager; navigation lifecycle is unchanged.
The `compose.lab.yaml` file is standalone and uses project name roboyard-lab.
Do not use plain `docker compose up` or merge the file with the old compose files.
No host ports are exposed. Cross-platform and cold-start regression are pending.
