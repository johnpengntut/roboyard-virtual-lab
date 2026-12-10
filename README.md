# RoboYard Virtual Lab — Installation, Operation, and Validation Guide

**ROS2 / C / TCP-IP Workshop | macOS + Windows WSL2**  
Document version: 1.1 (2026-12-10) | Release candidate: `v0.3.2-network-rc2`  
Public repository: https://github.com/johnpengntut/roboyard-virtual-lab

> This guide is intended for students with a background in Linux, C, and network/system programming who are new to ROS2. Choose **only one of paths A, B, or C** based on your computer, then follow the shared steps. Do not follow all three installation paths.
>
> Validation status: successful tests have been reported on Mac Apple Silicon with OrbStack. Windows WSL2 with Docker Desktop and WSL2 with Native Docker Engine are installation paths awaiting runtime validation. Mac Docker Desktop and Intel Macs also require actual testing. This guide does not establish that Windows validation has passed. RC2 adds a post-run navigation dashboard; its real ROS2 runtime must still be validated on each target platform. The RC1 core navigation, C Explorer, and TCP Gateway remain unchanged. The RC2 tag must be published by the maintainer before using the clone commands below; an RC1 checkout does not support `--plot`.

## 0. Choose Your Installation Path

| Current environment | Path | What to do |
|---|---|---|
| Mac with OrbStack or Docker Desktop already installed | A | Start the existing runtime and verify Git and Docker |
| Mac without a Docker runtime | A | Install either OrbStack or Docker Desktop |
| Windows WSL2 Ubuntu 24.04 with working Docker Desktop WSL integration | **B** | Reuse Desktop; **do not install Native Engine** |
| Windows WSL2 Ubuntu 24.04 with Docker Desktop installed but integration disabled for this distro | B or C | Enable integration for B, or keep integration disabled and use C with IT approval |
| Windows WSL2 Ubuntu 24.04 with Native Engine | C | Reuse the working engine and verify services and permissions |
| Windows WSL2 Ubuntu 24.04 without Docker | C | Install Native Engine with administrator approval, or choose B and install Desktop |

After completing A, B, or C, all students follow Sections 4–9. Students with prebuilt classroom images can verify the source and images in Section 4 and proceed directly to Section 6. Instructors performing first-time validation should complete Sections 5–8 in full.

## 1. System Requirements and Precautions

- A 64-bit Apple Silicon (arm64) or conventional Intel/AMD (amd64) computer. Windows on ARM requires separate validation and is not covered by the current AMD64 acceptance test.
- Windows: WSL2 with Ubuntu 24.04. Mac: a supported version of macOS and a Linux container runtime.
- Recommended resources: approximately 8 GB of RAM available to Docker/WSL and at least 30 GB of free disk space (planning recommendations, not measured minimum requirements). Network access to GitHub, Docker Hub, Ubuntu, and ROS package repositories is required.
- Install Git and Docker/Compose only. **Do not install ROS2, Nav2, GCC, Python ROS packages, or GitHub CLI on the Mac or WSL host for this workshop.** The images supply ROS2 and the C compiler tools.
- The repository is public. Reading or cloning it does not require a GitHub account, Gmail password, personal access token (PAT), or authenticator.
- Use a regular user account for Git and Workshop operations. Do not use `sudo git clone` or `sudo ./scripts/workshop`.
- Classroom installations require prior IT approval for software installation, Docker permissions, and licensing. The Docker group grants root-level privileges. Docker Desktop and OrbStack licensing must suit the institution's actual usage.
- Do not use `docker system prune -a`, `wsl --unregister`, factory reset, or delete other projects' images or containers.

### Where to Run Commands

| Label | Execution environment |
|---|---|
| Mac Terminal | macOS host, not an OrbStack Linux VM or a container |
| Windows PowerShell | Windows host (regular user account; ask IT for administrator access only when installation requires it) |
| WSL Ubuntu | Ubuntu 24.04 Bash terminal, not PowerShell |
| Shared Bash | Mac Terminal or WSL Ubuntu; do not run host Docker commands inside a container |
| Container | Enter using `./scripts/lab shell` or `./scripts/workshop shell` |

---

## 2. Mac Installation (Path A)

### A1. Check Mac and Git

**Mac Terminal**：

```bash
uname -m
sw_vers
git --version
```

Apple Silicon should report `arm64`; Intel Mac should report `x86_64`. If a Rosetta terminal on Apple Silicon reports x86_64, switch to a native terminal.

If Git is not installed, run:

```bash
xcode-select --install
```

Complete the macOS installation dialog, then run `git --version` again. If Homebrew is already available, `brew install git` is an alternative. You do not need both methods.

### A2. Check Whether Docker Is Already Available

```bash
docker version
docker compose version
docker context ls
```

If the Docker client, server, and Compose all work, skip to A4. Do not replace a working Docker Desktop installation just because this guide recommends OrbStack.

### A3. If No Docker Runtime Is Available, Install One of the Following

**Option A3-1: OrbStack (Mac development baseline)**

1. Download the appropriate version from https://orbstack.dev/download, open the app, and complete the initial setup.
2. If Homebrew is already available, you may use `brew install orbstack` instead.
3. Start OrbStack and allow the Docker runtime to become ready. Follow any CLI installation prompts.

**Option A3-2: Docker Desktop for Mac**

1. Visit https://docs.docker.com/desktop/setup/install/mac-install/ and choose the Apple Silicon or Intel installer.
2. Install the Docker app in Applications and launch it. Complete the required configuration and accept the applicable terms.
3. Wait until the runtime is operational before returning to Terminal.

If both runtimes are already installed, choose only one for this experiment. Do not switch Docker contexts between building and running. Do not stop a runtime used by other projects. If the context is incorrect, inspect `docker context ls` and `docker context inspect`, identify the intended local engine, then select its actual context name rather than guessing.

### A4. Validate the Mac Environment

```bash
docker version
docker compose version
docker context show
docker info --format 'OS={{.OSType}} Arch={{.Architecture}} Engine={{.OperatingSystem}}'
docker run --rm hello-world
```

You should see server information, a Linux engine, the Compose version, and `Hello from Docker!`. On Apple Silicon, the expected engine architecture is `aarch64`/`arm64`; on Intel, it is `x86_64`/`amd64`.

For full validation, connect the Mac to power, keep its lid open, and run `caffeinate -is` in a separate Mac Terminal. Press Ctrl+C after testing. Lifecycle anomalies were previously observed after Mac sleep; the root cause remains unconfirmed. Avoid sleep or runtime switching during testing.

**Path A is complete. Continue to Section 4.**

---

## 3. Windows WSL2 Installation (Path B or C)

### W0. Check Windows and WSL

**Windows PowerShell**：

```powershell
wsl --version
wsl --status
wsl -l -v
Test-Path 'C:\Program Files\Docker\Docker\Docker Desktop.exe'
Get-Process '*docker*' -ErrorAction SilentlyContinue
```

The expected VERSION for Ubuntu-24.04 is `2`. Use the actual distribution name shown by `wsl -l -v`; it may be `Ubuntu` instead of `Ubuntu-24.04`. A False result from `Test-Path` only means that the default installation path was not found. Also check the Start menu or installed apps.

If Ubuntu 24.04 is already installed under WSL2, keep the existing distribution and do not reinstall it. If WSL1 is in use, WSL is disabled or outdated, or Ubuntu 24.04 is missing, ask IT to assess backups and permissions before proceeding. For example, in an authorized PowerShell session:

```powershell
wsl --update
wsl --list --online
wsl --install -d Ubuntu-24.04
```

Run installation commands only when the environment is not already installed. Restart and create an Ubuntu user when prompted. If an existing WSL1 distribution needs conversion, ask IT to back it up first, then use `wsl --set-version <actual-name> 2`. Do not rebuild the classroom recovery image unnecessarily.

Open Ubuntu (substitute your actual distribution name if different):

```powershell
wsl -d Ubuntu-24.04
```

### W1. Basic Ubuntu Environment and Git (Shared by B and C)

**WSL Ubuntu**：

```bash
uname -m
cat /etc/os-release
whoami
ps -p 1 -o comm=
free -h
df -h ~
sudo apt update
sudo apt install -y git ca-certificates curl
git --version
```

A typical classroom PC should report `x86_64` and Ubuntu `24.04`. Students who already have Git can skip its installation. If sudo access is unavailable and required tools are missing, ask IT to preinstall them rather than using the instructor's account.

### W2. Docker Preflight (Choose B or C)

```bash
command -v docker
docker version
docker compose version
docker context ls
docker info --format 'OS={{.OSType}} Arch={{.Architecture}} Engine={{.OperatingSystem}}'
```

Also check for Docker packages installed directly in Ubuntu:

```bash
dpkg -l | grep -E 'docker|containerd|runc' || true
ps -ef | grep '[d]ockerd' || true
```

If PID 1 is `systemd`, you can also check `systemctl is-active docker`. The Desktop path does not require Ubuntu's own `docker.service` to be active.

- Docker Desktop is already installed and its integration works: choose B.
- Desktop is installed, but integration is not enabled for this distro (including the message recommending activation of WSL integration): choose B to enable it, or choose C if IT approves a separate Native Engine. Do not enable both for the same distro.
- Native Docker Engine already works: choose C and skip reinstallation.
- Neither is installed: choose C with IT approval, or install Desktop separately and choose B.
- If you cannot identify the connected engine, both environments are mixed, or `DOCKER_HOST` points to a remote engine, stop and ask IT to confirm. Do not arbitrarily remove packages, reset contexts, or expose the Docker socket to make a command work.

### B. Windows with Docker Desktop Already Installed (Priority Validation Path)

#### B1. Start and Configure Docker Desktop on Windows

1. Open Docker Desktop from the Windows Start menu and confirm that its engine has started.
2. Settings → General: confirm that the WSL 2 based engine is enabled (some versions enable it by default and do not show the option).
3. Settings → Resources → WSL Integration: enable the actual Ubuntu 24.04 distribution you are using, then apply or restart if prompted.
4. Confirm that Linux containers, not Windows containers, are selected. If WSL Integration is missing, check whether Windows container mode is active.
5. Close and reopen Ubuntu Terminal, then validate the environment.

If Desktop is not yet installed and you choose this path, ask IT to install it using https://docs.docker.com/desktop/setup/install/windows-install/. The official WSL integration guide is https://docs.docker.com/desktop/features/wsl/. If a Native Engine or CLI is already installed, have the administrator plan the migration first to avoid conflicts within the same distribution.

#### B2. Validate from Ubuntu (Without sudo)

```bash
docker version
docker compose version
docker context ls
docker info --format 'OS={{.OSType}} Arch={{.Architecture}} Engine={{.OperatingSystem}}'
docker run --rm hello-world
```

You should obtain client and server information, Compose, a Linux engine, and `Hello from Docker!`. The Engine field usually identifies Docker Desktop; typical PC architecture is x86_64/amd64. The WSL context may still be named `default`, so do not identify the engine by the context name alone.

**Do not run Path C commands such as `apt install docker-ce`, `systemctl enable docker`, `usermod -aG docker`, or Docker APT repository setup.** Docker Desktop manages the engine; a working Docker command in Ubuntu is sufficient. If you see `docker: command not found`, return to B1 and check integration. If the server is unreachable, confirm that Desktop's engine is running and verify the context. Do not use `chmod 666 /var/run/docker.sock`.

**Path B is complete. Skip directly to Section 4 (do not follow Path C installation commands).**

### C. WSL Native Docker Engine (Without Docker Desktop Integration)

Follow this path only after confirming that the selected Ubuntu distribution does not use Desktop integration and obtaining administrator approval. Docker Desktop may remain installed on Windows or serve other distros. In Desktop Settings → Resources → WSL Integration, keep the selected distro disabled; if it is the default distro, also disable integration with the default distro. If you cannot confirm this, ask IT before proceeding. Quit Desktop only if no other project depends on it. Verify that no Desktop socket, remote Docker context, or existing incompatible Docker package is being used in this Ubuntu distro. If Native Docker and Compose already work, skip to C4. If existing Docker/containerd packages need replacement, ask IT to review them first; do not remove them directly.

#### C1. Check systemd

**WSL Ubuntu**：

```bash
ps -p 1 -o comm=
```

If the output is `systemd`, skip to C2. Otherwise, first confirm that your WSL version supports systemd, then edit:

```bash
sudo nano /etc/wsl.conf
```

Keep existing settings. If a `[boot]` section already exists, set `systemd=true` in that section rather than adding a duplicate section:

```ini
[boot]
systemd=true
```

Save and exit the Ubuntu shell. Ensure that no important tasks are running in this distribution. In **Windows PowerShell**, terminate the selected distribution using its actual name:

```powershell
wsl --terminate Ubuntu-24.04
wsl -d Ubuntu-24.04
```

Back in **WSL Ubuntu**, run `ps -p 1 -o comm=` again. If systemd still does not appear, follow Microsoft documentation and IT guidance. Do not indiscriminately shut down all of WSL or other projects.

#### C2. Install Official Docker APT Packages

**WSL Ubuntu** — only for a clean environment without conflicting packages:

```bash
sudo apt update
sudo apt install -y ca-certificates curl git
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
```

Copy the entire block below to add the official Docker package repository. If the same repository or an older `.list` configuration already exists, inspect it first and do not add a duplicate:

```bash
sudo tee /etc/apt/sources.list.d/docker.sources <<EOF_APT
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF_APT
```

```bash
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin
```

Do not mix these packages with Ubuntu's `docker.io` or the legacy `docker-compose` package. If `containerd`, `runc`, or similar components are already used by other services, ask IT to review dependencies first. Official installation guide: https://docs.docker.com/engine/install/ubuntu/.

#### C3. Start Services and Configure User Permissions

```bash
sudo systemctl enable --now docker
systemctl is-active docker
systemctl is-active containerd
```

Both services should report `active`. Run the following only if regular students are authorized to operate Docker directly:

```bash
sudo usermod -aG docker "$USER"
newgrp docker
```

`newgrp` opens a new shell. Alternatively, sign out and reopen Ubuntu. Use `id` to check group membership. The Docker group grants root-level privileges and requires classroom administrator approval. Do not make the Docker socket writable by everyone.

#### C4. Validate Native Engine

```bash
systemctl is-active docker
docker version
docker compose version
docker context ls
docker info --format 'OS={{.OSType}} Arch={{.Architecture}} Engine={{.OperatingSystem}}'
docker run --rm hello-world
```

Confirm that this is the local Linux engine, not Docker Desktop or a remote engine. Continue to the shared steps only after `hello-world` succeeds. If systemd services are healthy but access is denied, sign in again and verify group membership. If `docker compose` is unavailable, check the selected engine's Compose V2 installation.

**Path C is complete. Continue to Section 4.**

---

## 4. Shared Steps: Clone and Audit the Fixed Release (Mac / WSL)

Run everything below in **Shared Bash** (Mac host or WSL Ubuntu), not in Windows PowerShell.

The default macOS zsh can run the individual commands below. To keep `pipefail`, logging, and Bash syntax consistent in later steps, enter Bash first:

```bash
bash
```

If you are already in Bash, do not start another shell. Store the WSL repository in the Linux home directory (e.g., `~/Projects`) to avoid permission, line-ending, and performance issues associated with `/mnt/c`.

```bash
mkdir -p ~/Projects
cd ~/Projects
git clone --branch v0.3.2-network-rc2 \
  https://github.com/johnpengntut/roboyard-virtual-lab.git
cd roboyard-virtual-lab
git describe --tags --exact-match
git rev-parse HEAD
git status --short
```

The expected tag is `v0.3.2-network-rc2`. A fresh clone should produce no status output. A detached HEAD is normal when validating a fixed tag. If a directory with the same name already exists, **do not delete it**. Clone into a new directory instead:

```bash
cd ~/Projects
git clone --branch v0.3.2-network-rc2 \
  https://github.com/johnpengntut/roboyard-virtual-lab.git \
  roboyard-virtual-lab-rc2-test
cd roboyard-virtual-lab-rc2-test
```

Both directories use the same Compose project and image names. Do not run two copies of the teaching lab simultaneously on the same engine.

**Already tested RC1?** After the maintainer publishes RC2, shut down your own Workshop and Lab first (Section 8). In your existing RC1 checkout, preserve any local changes or test evidence and run:

```bash
git status --short
git fetch origin --tags
git switch --detach v0.3.2-network-rc2
git describe --tags --exact-match
```

If local modifications prevent switching, preserve them or use a separate clone; never force checkout. RC2 changes the host script and a Python tool read through the existing workspace bind mount, so **no image rebuild is needed solely for the dashboard** when the five RC1 images are already available and validated on that same engine and architecture. A first-time cold installation still requires Section 5.

```bash
./scripts/workshop audit
docker ps --format '{{.Names}}'
docker image ls --format '{{.Repository}}:{{.Tag}} {{.ID}}'
```

The audit should show the correct Git version, Docker server architecture, existing images, and core source differences, with no missing required file errors. If other RoboYard images already exist, record their origin, version, and architecture. Do not delete unknown images. For the initial cold-build validation, prefer an isolated engine or environment without existing RoboYard tags so that reusing older images is not mistaken for a cold build.

## 5. Pre-class or First-time Instructor Build (Shared)

### 5.1 Record This Validation Run

Remain in Bash at the repository root. Use a new directory for every validation run and preserve both successful and failed records.

```bash
set -o pipefail
RUN_DIR="$HOME/roboyard-validation/$(date -u +%Y%m%dT%H%M%SZ)-$$"
mkdir -p "$RUN_DIR"
echo "$RUN_DIR"
{
  date -u
  uname -a
  git rev-parse HEAD
  git describe --tags --exact-match
  docker context show
  docker version
  docker compose version
  docker info --format 'OS={{.OSType}} Arch={{.Architecture}} Engine={{.OperatingSystem}}'
} 2>&1 | tee "$RUN_DIR/00-environment.log"
./scripts/workshop audit 2>&1 | tee "$RUN_DIR/01-audit.log"
```

If any command fails, stop and resolve the issue before proceeding to the next gate. `pipefail` prevents a successful `tee` from hiding a failure in the preceding command. If you reopen the terminal during testing, restore the original `RUN_DIR` and enable `set -o pipefail` again, or create a new directory for a new run.

### 5.2 Build the Five Images

Confirm that no other user or project is using a lab with the same name, old manual T1–T5 containers, or old Workshop development containers. If an old teaching lab belongs to you, run `./scripts/workshop down` followed by `./scripts/lab down`. Do not stop Phase 1B PICO-CAR or other projects.

```bash
./scripts/workshop build 2>&1 | tee "$RUN_DIR/02-build.log"
```

The first build downloads ROS2/Ubuntu packages and compiles C programs. Duration depends on the network and hardware. Do not let the computer sleep during the build. The build script creates any missing first three base images and rebuilds the Workshop and Client images:

| Image | Purpose |
|---|---|
| `roboyard-ros:0.1` | ROS2 Jazzy, simulator, and DDS tools |
| `roboyard-nav:0.3` | Nav2、Map、Navigation |
| `roboyard-dev:0.1` | C development tools and ROS2 C libraries |
| `roboyard-workshop:0.3.2` | Compiled C Explorer and Gateway |
| `roboyard-workshop-client:0.3.2` | TCP client without ROS2 |

On success, the script lists all five image tags, OS/architecture, and image IDs. On a typical WSL PC, all should be `linux/amd64`; on Apple Silicon, all should be `linux/arm64`. IDs depend on current base package versions and architecture and do not need to match the Mac IDs.

```bash
for image in roboyard-ros:0.1 roboyard-nav:0.3 roboyard-dev:0.1 \
             roboyard-workshop:0.3.2 roboyard-workshop-client:0.3.2; do
  docker image inspect --format '{{index .RepoTags 0}} {{.Os}}/{{.Architecture}} {{.Id}}' "$image"
done | tee "$RUN_DIR/03-images.log"
```

To record ROS/Nav2 package versions when needed:

```bash
docker run --rm --entrypoint dpkg-query roboyard-nav:0.3 \
  -W 'ros-jazzy-nav2-*' 'ros-jazzy-rmw-*' \
  > "$RUN_DIR/04-ros-packages.log"
```

APT dependencies are not fully pinned, so images on different platforms cannot be claimed to be bit-for-bit identical. Students using prebuilt images need only verify the five tags, architectures, and instructor-specified sources. After modifying C source code, run `./scripts/workshop build` to update the Workshop image.

## 6. Full Platform Validation (First-time Instructor Installation; Not Required for Every Student Session)

### 6.1 Start the Lab and Check Readiness

```bash
./scripts/lab up 2>&1 | tee "$RUN_DIR/05-readiness.log"
```

The expected final messages are `READINESS FULL: PASS` and `LAB READY`, with all 18 readiness checks passing. Startup checks the base services before launching Navigation. If readiness fails, do not proceed with navigation.

```bash
./scripts/lab status 2>&1 | tee "$RUN_DIR/06-status.log"
```

The five services — simulator, map, localization, navigation, and monitor — should be running normally. The system uses ROS_DOMAIN_ID=42, Fast DDS, and a dedicated Docker bridge network. No ROS2 ports need to be opened to Windows.

### 6.2 Navigation Regression (Optional for Students; Required for Platform Validation)

Students and initial smoke-test users may skip directly to Section 6.3 to save time. Record the regression as NOT RUN until it is actually completed. For formal platform acceptance, run all ten cases from a fresh origin before sending any other goals, or reset the lab and run them later:

```bash
./scripts/lab test 2>&1 | tee "$RUN_DIR/07-navigation.log"
```

Expected output:

```text
Passed: 10/10
Executed: 10/10
OVERALL: PASS
```

Raw CSV files, summaries, and automatically generated logs are also stored in `workspace/tests/results/`. Preserve them even if the test fails. Before retesting, shut down Workshop and exit any additional containers you started on the same network, then reset the lab:

```bash
./scripts/workshop down
./scripts/lab reset
```

Do not issue navigation commands while regression is running. Successful readiness is not a Navigation PASS, and the presence of an action endpoint alone does not establish correct lifecycle state or functionality.

### 6.3 C Explorer and TCP Gateway

```bash
./scripts/workshop graph nodes 2>&1 | tee "$RUN_DIR/08-nodes.log"
./scripts/workshop endpoints /map 2>&1 | tee "$RUN_DIR/09-map.log"
./scripts/workshop gateway 2>&1 | tee "$RUN_DIR/10-gateway.log"
```

Expect `GATEWAY READY`. Then run:

```bash
./scripts/workshop verify 2>&1 | tee "$RUN_DIR/11-verify.log"
```

Expect `WORKSHOP VERIFY: PASS`. The script checks the live graph, `/odom` type, `/cmd_vel` and `/map` endpoints and QoS, PING, and the invalid-command response. `verify` validates graph and TCP queries, not every ROS2 data flow. Navigation is validated separately in Section 6.2; a skipped regression is not a navigation PASS.

```bash
./scripts/workshop client PING
./scripts/workshop client NODES
./scripts/workshop client TOPICS
./scripts/workshop client 'TOPIC /cmd_vel'
./scripts/workshop client 'TOPIC /map'
```

PING should return `PONG`. For `/cmd_vel`, expect one PUB `/velocity_smoother` and one SUB `/robot_simulator`, type `geometry_msgs/msg/Twist`, with RELIABLE/VOLATILE QoS. For `/map`, expect one PUB `/map_server` and local/global costmap SUBs, type `nav_msgs/msg/OccupancyGrid`, with RELIABLE/TRANSIENT_LOCAL QoS. A previous Mac run discovered 128 PUB and 89 SUB endpoints; Windows does not need to report identical totals. History UNKNOWN/Depth 0 does not mean that no queue exists.

The Gateway supports only PING, NODES, TOPICS, and TOPIC (limited to `/cmd_vel` and `/map`). Port 9001 is used inside the lab bridge only and is not published to the host. The service has no authentication or TLS and is intended for a trusted local teaching environment. Do not expose it to a LAN or the Internet.

### 6.4 Optional RC2 Navigation Dashboard (Instructor / Platform Smoke Test)

The dashboard is a separate one-goal test, not a replacement for the ten-case regression. If you have already run Section 6.2, a text-mode navigation demo, or any other navigation goal, reset first. Exit manually opened containers attached to the Lab network before reset.

```bash
./scripts/workshop down
./scripts/lab reset
./scripts/workshop navigate --plot 2>&1 | tee "$RUN_DIR/12-navigation-plot.log"
```

The command uses the existing `monitor` container and its bind-mounted `workspace`. It subscribes to `/map`, `/tf_static`, `/odom`, `/plan`, and the navigation action status, then sends exactly one NavigateToPose goal at (5, 3), yaw 0, after checking the fresh stationary origin, static identity map-to-odom transform, map, and action server. The dashboard is produced after the run; it is **not a live viewer**. No graphical packages, host Python installation, HTTP server, host port or new Docker image are required. The observer does not publish `/cmd_vel` or `/tf`.

Expect `Action: SUCCEEDED; Nav2 error_code=0` and `NAVIGATION PLOT: PASS`. The separate single-demo checks require a captured initial plan, at least 10 odometry samples, position error ≤ 0.10 m, yaw error ≤ 5°, stopped final velocity, and maximum odometry timestamp gap ≤ 0.15 s. The one-goal success is not a physical safety or collision-clearance test. Save the host output directory printed by the script, including all files even if a check fails.

If a run is interrupted or times out, the tool attempts to cancel its accepted goal, but a disconnect or Ctrl+C is not proof of cancellation. Stop Workshop, then stop/reset Lab before sending another goal. Never run the plot command, the text navigation command, and the regression concurrently. Re-run the Gateway if you shut it down for reset.

## 7. Student Workshop: Three Core Experiments

This section assumes the instructor has prepared all five images, the repository, and a working Docker environment. If you have just completed Section 6, run `./scripts/workshop down` and `./scripts/lab reset` first so the navigation demonstration begins from the initial position. For a fresh lab, simply run `./scripts/lab up`.

### Experiment 1 — Understand ROS2 Architecture

```bash
./scripts/lab up
./scripts/workshop graph all
./scripts/workshop navigate --plot
```

The navigation goal is (5, 3) in the map frame, and the action is expected to succeed. Run only on a fresh lab with no other active navigation goals. Before repeating the demonstration, stop the Gateway and reset the lab. This is a simulation with a static map and ideal localization, not a validation of a physical robot, localization accuracy, or collision avoidance safety.

**Open the dashboard in a browser.** Each run creates a distinct directory under `workspace/workshop/results/navigation-<UTC timestamp>-<suffix>/`. The terminal prints its exact host path. From the repository root, the following finds the latest run directory (use the printed path instead if several runs exist):

```bash
D=$(ls -td workspace/workshop/results/navigation-*/ | sed -n '1p')
D=$(cd "$D" && pwd)
ls -lh "$D"
```

**Mac Terminal:**

```bash
open "$D/navigation_dashboard.html"
```

**WSL Ubuntu (Windows browser):**

```bash
explorer.exe "$(wslpath -w "$D")"
```

Open `navigation_dashboard.html` in the Windows file explorer using Edge or Chrome. If Windows interop is disabled, copy the complete result directory to an IT-approved persistent folder accessible to Windows and open the HTML there. No localhost web server is needed. Keep the CSV and JSON files together with the HTML if you want the links to work.

| Output | Content |
|---|---|
| `navigation_dashboard.html` | Self-contained SVG map, first observed plan, actual odometry trajectory, start/goal/end, and run metrics |
| `navigation_trajectory.csv` | Receive-elapsed time, pose, velocities, and ROS odometry stamp |
| `navigation_plan.csv` | First qualifying `/plan` observed after dispatch; not the entire sequence of replans |
| `navigation_map.json` | Captured occupancy grid (if received) |
| `navigation_summary.json` | Action status, error code, single-demo checks and metrics |
| `navigation_result.log` | Actual run output and failure details |

The overlay uses the identity `map → odom` transform of this simulation; it is not a general localization viewer. A failed or incomplete run must be labelled as such, and missing data are not fabricated. The original text-only command remains available: `./scripts/workshop navigate`. Choose only one mode per fresh run.

Teaching question: how does a read-only subscription let a tool draw the navigation path without changing robot control? The observer also uses an existing Action Client to trigger this one demonstration. Its Python implementation is in `workspace/tools/navigation_plot.py`; the C framework examples and TCP Gateway are unchanged.

Explore the actual relationships among nodes, topics, services, and actions:

```bash
./scripts/workshop endpoints /cmd_vel
./scripts/workshop endpoints /map
./scripts/lab shell
```

Run **inside the container**:

```bash
ros2 node list
ros2 topic list -t
ros2 service list -t
ros2 action list -t
ros2 node info /controller_server
exit
```

### Experiment 2 — Program ROS2 in C

Return to **Host Bash** and read the following files:

- `workspace/workshop_smoke/main.c`: minimal rcl node initialization and cleanup (source example, not a prebuilt Workshop executable).
- `workspace/src/roboyard_c_explorer/src/ros_graph.c`：Node/Topic/Service Graph API。
- `workspace/src/roboyard_c_explorer/src/ros_endpoints.c`: publishers, subscribers, and QoS.
- `CMakeLists.txt` and `package.xml` in the same package: ament/colcon build configuration.

```bash
./scripts/workshop graph nodes
./scripts/workshop endpoints /map
```

Use a text editor to inspect the source. If you modify C code, run `./scripts/workshop down` followed by `./scripts/workshop build` to recompile it. The existing simulator and Nav2 do not need modification. To retain changes, create a branch in your own clone rather than modifying the public repository directly.

Optional: examine underlying Linux behavior:

```bash
./scripts/workshop shell
```

**Inside the container**:

```bash
ldd /opt/roboyard/install/lib/roboyard_c_explorer/ros_graph
strace -f -e trace=network,clone,clone3,futex \
  /opt/roboyard/install/lib/roboyard_c_explorer/ros_graph nodes
exit
```

If platform policy restricts ptrace, use the instructor's recorded trace instead of adding `--privileged` or weakening security policies. Compare POSIX system calls with the ROS2 framework abstraction.

### Experiment 3 — Integrate with TCP/IP

```bash
./scripts/workshop gateway
./scripts/workshop client PING
./scripts/workshop client NODES
./scripts/workshop client 'TOPIC /cmd_vel'
```

Read `workspace/workshop/release/tcp_client.c`, `workspace/src/roboyard_c_gateway/src/ros_gateway.c`, and `graph_ros.c`. Consider how a non-ROS client uses conventional TCP to query ROS2 without affecting robot control commands.

```text
Non-ROS C Client -- TCP:9001 --> Pure C ROS2 Gateway
                                      |
                                    rcl/rmw
                                      |
                                    Fast DDS
                                      |
                            Existing ROS2 Lab (domain 42)
```

## 8. Shutdown, Save Results, and Restart Later

Exit any container shells you opened, then shut down Workshop before Lab:

```bash
./scripts/workshop down
./scripts/lab down
docker ps --filter label=com.docker.compose.project=roboyard-workshop
docker ps --filter label=com.docker.compose.project=roboyard-lab
```

Neither project should have running containers. If the external network is still used by other manually started containers, identify their owners and gracefully exit your own work. Do not forcibly delete the network. For formal validation, also save the output above and the relevant project results from `docker ps -a`. Mac users may stop caffeinate.

When using the same validated images again, you do not need to repeat APT installation, cloning, or building:

```bash
cd ~/Projects/roboyard-virtual-lab
./scripts/lab up
./scripts/workshop gateway
```

Use your actual clone directory if it differs. After restarting Windows or restoring the classroom system, confirm that Docker Engine, the repository, and the images still exist. If restoration removed them, prepare the environment again using this guide.

### Validation Record (Instructor to Complete)

| Item | Actual result / PASS / FAIL |
|---|---|
| Date / computer / Windows or macOS version | |
| WSL distribution / WSL version (if applicable) | |
| Runtime（OrbStack / Desktop / Native） | |
| Git Tag / Commit SHA | |
| Docker / Compose versions | |
| Five image IDs and native architecture | |
| Fresh build or existing image reuse | |
| Readiness 18/18 | |
| Navigation Regression 10/10 | |
| C Graph / Endpoint execution results | |
| Gateway READY / WORKSHOP VERIFY: PASS | |
| RC2 NAVIGATION PLOT / dashboard captured (separate from regression) | |
| Successful shutdown | |
| Failure records, fixes, or unresolved issues | |

Submit the necessary logs from `RUN_DIR`, the original Navigation summary, relevant screenshots, and actual results. Do not submit credentials or large duplicate logs. Record WSL Desktop and Native results separately; one does not establish the other. In a classroom recovery environment, copy evidence to an institution-approved persistent storage location before restarting. Do not move the working source repository to `/mnt/c` for execution.

## 9. Troubleshooting

| Symptom | Recommended first action |
|---|---|
| `docker: command not found` | Desktop path: enable WSL integration. Native path: ensure Desktop integration stays disabled for this distro and verify installation. Mac: check the runtime app and CLI. Do not mix installations. |
| `Cannot connect to the Docker daemon` | Desktop: start the app. Native: run `systemctl status docker --no-pager`. Mac: check the runtime and context. |
| Socket permission denied | Native: sign in again with approved permissions and check `id`. Desktop: verify integration. Do not use `chmod 666`. |
| `docker compose` is unavailable | Check that the selected runtime provides Compose V2. Do not switch to the legacy `docker-compose`. |
| `git clone` fails | Verify network connectivity and the public URL. Reading this repository does not require a token. If the target directory already exists, use a new directory rather than deleting existing data. |
| `Permission denied` when running a script | Use `git ls-files -s scripts/lab scripts/workshop` to check executable mode. On WSL, clone into the Linux home directory. If executable permissions are actually missing, use `chmod +x scripts/lab scripts/workshop` and record the correction. |
| `bad interpreter` or CRLF | Confirm that the clone was made using native Linux/macOS Git. Inspect with `file scripts/lab scripts/workshop`. Avoid Windows editors changing line endings, and preserve the original evidence. |
| Wrong architecture / exec format error | Check `docker context show`, `docker info`, and image OS/architecture. Do not load a Mac ARM64 image into AMD64 WSL or force architecture emulation. |
| Build download or APT failure | Preserve the build log. Check DNS, proxy, campus firewall, and free disk space; retry after confirming connectivity. Do not use insecure sources or disable TLS verification. |
| Lab Readiness FAIL | Run `./scripts/lab status`, `./scripts/lab logs`, and `./scripts/lab logs navigation`. Preserve logs and inspect resources and lifecycle state. Do not navigate until readiness passes. |
| Regression does not start at the origin | Run `./scripts/workshop down`, exit manually started containers you own, and run `./scripts/lab reset` before retesting. Preserve the first result. |
| `navigate --plot` prints usage | Check the Git tag: RC1 does not support this option. Use the published RC2 tag. |
| Plot preflight or single-demo check FAIL | Preserve the exact output folder and log, check `./scripts/lab status` and `./scripts/lab logs navigation`, stop Workshop and reset Lab to origin before retrying. Do not use a prior dashboard as proof of this run. |
| Dashboard not visible in Windows | Use the printed output directory and `explorer.exe` / `wslpath` as in Section 7. Do not expose a network port just to open a local file. |
| Gateway startup or VERIFY FAIL | Confirm Lab FULL PASS; run `docker compose -p roboyard-workshop -f compose.workshop.yaml logs --tail 100 gateway` and inspect discovery, topics, and client responses. |
| Shutdown fails / network in use | Run `docker ps --filter network=roboyard-lab_robotnet`. Exit additional containers you started; do not forcibly terminate other projects. |
| Container-generated logs are owned by root | This can occur with Native Engine. Save them first if readable. If permissions must be changed, obtain IT approval and adjust only the specific generated results directory, not the entire home directory or repository recursively. |

## 10. Classroom Deployment Recommendations for Restore-on-Reboot Systems

- Before class, IT should verify Windows/WSL2, Ubuntu 24.04, one selected Docker runtime, Git, permissions, and licensing.
- Perform a cold installation on a representative classroom PC first, then create a recovery baseline containing the prepared images or have IT provide prebuilt images of the appropriate architecture. Avoid having the whole class download large ROS packages simultaneously during the single Workshop session.
- Test whether Docker, Ubuntu, and images remain available after reboot or restoration. If Docker Desktop integration depends on per-user settings, retest with an actual student account.
- For the actual class, retain only the three experiments in Section 7 and shutdown in Section 8. The instructor keeps the full installation validation evidence; students need not run all ten regression cases every session.
- This release does not add AI, Foxglove, physical robot control, or other Gateway functions. Containers and shared interfaces belonging to other workstreams remain unchanged.

## 11. References

This guide is based on the actual RC1 repository scripts and the RC2 incremental visualization patch. Existing RC1 links below document the unchanged baseline; the new plot option requires the RC2 source. The English README is intended for the repository root. Runtime acceptance of the new feature remains pending until the recorded run is reviewed.

- [RC1 Workshop script](https://github.com/johnpengntut/roboyard-virtual-lab/blob/v0.3.2-network-rc1/scripts/workshop)
- [RC1 Lab script](https://github.com/johnpengntut/roboyard-virtual-lab/blob/v0.3.2-network-rc1/scripts/lab)
- [RC1 Workshop Quickstart](https://github.com/johnpengntut/roboyard-virtual-lab/blob/v0.3.2-network-rc1/docs/WORKSHOP_QUICKSTART.md)
- [Nav2 Jazzy NavigateToPose action](https://api.nav2.org/actions/jazzy/navigatetopose.html)
- [RC1 WSL Setup](https://github.com/johnpengntut/roboyard-virtual-lab/blob/v0.3.2-network-rc1/docs/WORKSHOP_WSL_SETUP.md)
- [Microsoft WSL installation](https://learn.microsoft.com/windows/wsl/install)
- [Microsoft WSL systemd](https://learn.microsoft.com/windows/wsl/systemd)
- [Docker Desktop WSL2 backend](https://docs.docker.com/desktop/features/wsl/)
- [Docker Desktop installation on Windows](https://docs.docker.com/desktop/setup/install/windows-install/)
- [Docker Desktop installation on Mac](https://docs.docker.com/desktop/setup/install/mac-install/)
- [Docker Engine installation on Ubuntu](https://docs.docker.com/engine/install/ubuntu/)
- [Docker Engine post-installation: non-root operation and permissions](https://docs.docker.com/engine/install/linux-postinstall/)
- [OrbStack Quick Start](https://docs.orbstack.dev/quick-start)

