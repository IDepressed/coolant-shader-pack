#!/usr/bin/env bash
# Installs what the test tools need on Ubuntu or Debian (your machine, WSL, or an agent sandbox such
# as a Codex environment), and fetches the release tags compare_profiles.py compares against.
# Run from the repository: bash tools/setup.sh
set -e
SUDO=""
if [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null 2>&1; then SUDO="sudo"; fi
$SUDO apt-get update
$SUDO apt-get install -y glslang-tools libegl-mesa0 libgl1-mesa-dri
python3 -m pip install PyOpenGL numpy pillow \
    || python3 -m pip install --break-system-packages PyOpenGL numpy pillow
# Sandboxes often clone without tags; compare_profiles.py needs v2 (and later release tags)
git fetch --tags origin 2>/dev/null || echo "Couldn't fetch tags. compare_profiles.py needs the v2 tag."
echo "Setup done. Next: cd tools && python3 validate.py"
