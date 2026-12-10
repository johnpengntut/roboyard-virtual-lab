# RoboYard — single-session ROS2 / C / TCP Workshop (v0.3.2-network candidate)

## Scope
One session, three learning objectives: understand ROS2 architecture, write/read ROS2 C framework code, finish with TCP/IP integration. No new robot behavior. Existing Simulator, Nav2, interfaces, and C Explorer source remain unchanged. The gateway is a teaching read-only introspection service, NOT Phase C physical robot gateway.

## Instructor: Mac acceptance, then WSL2
Before lab reset/down, exit any manually started `roboyard-workshop-dev`, `roboyard-tcp-server`, `roboyard-tcp-client` containers attached to `roboyard-lab_robotnet`. Inspect using `docker ps --filter network=roboyard-lab_robotnet`. Do not stop Phase 1B containers or prune Docker. Keep Mac awake on AC (`caffeinate -is` in a separate terminal). From repository root in Bash (on Mac default zsh works for individual commands):

```bash
./scripts/workshop audit
./scripts/workshop down
./scripts/lab down
./scripts/workshop build
./scripts/lab up
./scripts/lab test
./scripts/workshop graph nodes
./scripts/workshop endpoints /cmd_vel
./scripts/workshop gateway
./scripts/workshop verify
```

Expect: native image architecture (Mac ARM64; typical Windows AMD64), LAB READY with 18/18 checks, navigation regression 10/10 from a fresh origin, WORKSHOP VERIFY: PASS. `verify` checks live nodes/types, sole `/cmd_vel` publisher and subscriber, map endpoints and QoS, and explicit error response to invalid command. It does NOT verify actual data delivery by itself. Discovery count need not match Mac snapshot 217. For a fresh navigation demonstration after regression: `./scripts/workshop down; ./scripts/lab reset` first, then `./scripts/workshop navigate`. Never run two navigation goals or regression concurrently.

Keep raw output, previous failures, dependency versions, and commit IDs. A simple way to record the entire run is to run `bash` first and use `set -o pipefail` before piping each command into `tee` with unique filenames. Existing `lab test` saves its own logs. Do not mark Mac or WSL verified until actual results are recorded. P-07 sleep/continuity root cause remains open.

## Student: 3 steps, after instructor pre-build
1. **Understand:** `./scripts/lab up`; `./scripts/workshop graph all`; `./scripts/workshop navigate` (only from fresh origin). ROS2 CLI in `./scripts/lab shell`: `ros2 action list -t`, `ros2 node info /controller_server`.
2. **Program:** `./scripts/workshop build` (also recompile after editing C source); `./scripts/workshop graph nodes`; `./scripts/workshop endpoints /map`. Inspect `workspace/src/roboyard_c_explorer/src/ros_graph.c` and `ros_endpoints.c`. Observe `rcl_init`, `rcl_node_init`, Graph API, allocator/fini. `./scripts/workshop shell` opens the compiled developer image. There run `ldd /opt/roboyard/install/lib/roboyard_c_explorer/ros_graph`, or `strace -f -e trace=network,clone,clone3,futex /opt/roboyard/install/lib/roboyard_c_explorer/ros_graph nodes`. If ptrace policy denies strace, use previously recorded instructor trace; do not grant broad privileges.
3. **Integrate:** `./scripts/workshop gateway`; `./scripts/workshop client PING`; `./scripts/workshop client NODES`; `./scripts/workshop client TOPICS`; `./scripts/workshop client 'TOPIC /cmd_vel'`. Optional `./scripts/workshop client 'TOPIC /map'`. Compare the original C explorer and TCP output.

Shutdown in this order:
```bash
./scripts/workshop down
./scripts/lab down
```

## Implementation
- `workspace/src/roboyard_c_gateway/src/graph_ros.c`: compact FILE*-based adapter using the same API patterns as the validated explorers; no shell/CLI subprocess. Original explorers remain independent and unchanged.
- `src/ros_gateway.c`: sequential POSIX TCP listener, one connection/request. `include/net_io.h`: partial I/O and monotonic deadline.
- `workspace/workshop/release/tcp_client.c`: independent C client, no ROS library. Client built in Ubuntu image. `Dockerfile.workshop` compiles both ROS packages with colcon in native developer image. No host build binaries reused.
- TCP inside lab bridge only, port 9001 not published. DNS alias `roboyard-gateway`. Request ASCII LF. Four command types; TOPIC limited to /cmd_vel and /map. Response `OK <byte_count>\n` + exact bytes + EOF, or `ERR ...\n` + EOF. Client validates byte count and returns failure on error. 1024-byte request buffer, 1 MiB response acceptance, 5-second socket I/O deadlines per phase; DNS and ROS Graph calls are not hard real-time bounded. Graph snapshot is not atomic, QoS compatibility/data delivery not proved. PING tests TCP application only. Single-client demo; no auth, encryption or Internet exposure. Graph adapter can allocate a snapshot before checking response size; trusted local lab only.
- Build reuses existing baseline image tags to preserve Mac results. Fresh WSL builds missing images in dependency order. Dependencies are not pinned; record actual image IDs/package versions. `scripts/workshop build` rejects incompatible architecture; no cross-arch emulation intended. Existing manually built TCP Basic programs, if any, are not needed or overwritten. Rebuild after changes; if gateway running, restart it (`workshop down`, `workshop gateway`).

## Teaching outline (one 120–180 minute session)
1. ROS2 stack and real Nav2 data flow: node vs process; topics/services/actions; DDS discovery and QoS; demo `/navigate_to_pose`, `/cmd_vel`, `/odom`, `/map`.
2. Read/run C Graph Explorer: initialization, ament/colcon, Graph API and cleanup; endpoint output for map/velocity; explain unknown history/depth; show recorded clone/futex and ldd. Small exercise: compare `ros_graph nodes` vs `topics` and explain one pub/sub pair.
3. Non-ROS TCP client -> C gateway -> rcl/DDS; show TCP framing and send/recv; use PING then NODES then TOPIC. No additional lab for lifecycle client, odom subscriber, event notification, action programming or epoll.

Suggested 18–20 slides: stack (4), communication models (3), actual Nav2 system (3), C API and compile/run (4), system calls (2), TCP integration and recap (3). Use captured real outputs; mark expected examples separately. Final PPT revision follows the WSL run; this outline is not a new PPT.
