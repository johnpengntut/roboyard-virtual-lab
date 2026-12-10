# Windows WSL2 clean-install validation (candidate, not yet verified)

## Prerequisites (IT / teacher, before class)
Windows 11 (or supported Windows 10), virtualization enabled, adequate RAM/disk, network access to GitHub, Docker Hub and Ubuntu/ROS package repositories; confirm Docker Desktop licensing with institution. In elevated PowerShell:
```powershell
wsl --update
wsl --list --online
wsl --install -d Ubuntu-24.04
wsl -l -v
```
If already installed, do not reinstall or unregister. Restart if prompted. Ensure Ubuntu distribution is version 2. Install Docker Desktop, select WSL2 backend and enable integration for that Ubuntu under Settings > Resources > WSL Integration. Use Linux containers. Do not install a competing Docker Engine in the same distro merely to fix an integration problem.

Official references:
- https://learn.microsoft.com/windows/wsl/install
- https://docs.docker.com/desktop/features/wsl/
- https://docs.docker.com/desktop/features/wsl/best-practices/

## Source-only release
First complete Mac acceptance and commit reviewed source. No repository URL has been confirmed by the assistant. Obtain the actual authorized GitHub URL from the repo owner; do not publish tokens, personal logs or unwanted evidence. In WSL Ubuntu (not PowerShell):
```bash
sudo apt-get update
sudo apt-get install -y git ca-certificates
uname -m
docker version
docker compose version
mkdir -p ~/Projects
cd ~/Projects
# Replace REPO_URL and RELEASE_REF with the real repository and validated ref.
git clone REPO_URL roboyard-virtual-lab
cd roboyard-virtual-lab
git checkout RELEASE_REF
git status --short
./scripts/workshop audit
./scripts/workshop build
./scripts/lab up
./scripts/lab test
./scripts/workshop gateway
./scripts/workshop verify
./scripts/workshop down
./scripts/lab down
```
Use WSL Linux filesystem `~/Projects`, not `/mnt/c`. Use native AMD64 Docker server/images on x86_64 PCs; ARM Windows is a separate platform. Fresh native build proves deployment better than copying Mac ARM64 binaries. On an isolated clean machine with no existing RoboYard image tags, the script builds base -> Nav2 -> dev -> workshop -> independent client. If existing tags differ, audit them; do not remove shared images or force cleanup. Build uses current apt dependencies, so image IDs may differ. Save dependency versions and all test logs. A temporary private Git repo or `git bundle` can support pre-publication transfer; final GitHub clone must still be validated.

## Gate / evidence
- actual source commit/ref, WSL version (`wsl -l -v`), Docker version/server architecture, five image IDs/architecture and build logs;
- full readiness PASS (18 checks) and cold-start navigation 10/10; retain failed runs if any;
- C programs and gateway compiled with warnings-as-errors; `workshop verify` PASS;
- show `workshop graph nodes` and `workshop endpoints /map` output; `client NODES` and `client 'TOPIC /cmd_vel'`;
- clean shutdown of both projects; no Phase 1B changes;
- WSL PASS is not asserted until actual test evidence exists. Prepare class computers/images before class.
