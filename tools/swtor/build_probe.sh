#!/usr/bin/env bash
# Builds the BASE-01 probe DLL: the DXVK 3.2.1 release commit plus one switch that
# enables RenderDoc's Vulkan layer from a marker file. Needed because the SWTOR
# launcher does not pass the environment through to swtor.exe, so
# launch-measure.cmd cannot enable the layer. x64 only. Run inside WSL:
#   bash /mnt/c/Users/Schuldakt/Documents/dxvk-swtor/tools/swtor/build_probe.sh
# This is not the fork and not the stock build of plan 01-06.
set -euo pipefail
SRC=/mnt/c/Users/Schuldakt/Documents/dxvk-swtor
WORK=$HOME/dxvk-swtor-build
BASE=83247ae0
OUT=$WORK/out-probe

if [ ! -d "$WORK/.git" ]; then
  git clone --no-checkout "$SRC" "$WORK"
fi
cd "$WORK"
git fetch --quiet origin
git checkout --quiet --detach "$BASE"
git reset --quiet --hard "$BASE"
git submodule update --init --recursive --quiet
# Meson runs `git describe` without --tags, so the tag must be annotated.
git tag -d v3.2.1 >/dev/null 2>&1 || true
git -c user.name=probe -c user.email=probe@localhost tag -a v3.2.1 "$BASE" -m "DXVK 3.2.1 release commit"

python3 - <<'PY'
import io
p = "src/dxvk/dxvk_instance.cpp"
s = io.open(p, encoding="utf-8", newline="").read()
anchor = "    // Load Vulkan library\n"
assert s.count(anchor) == 1, "anchor not found exactly once"
patch = (
  "#ifdef _WIN32\n"
  "    // Probe build only: lets RenderDoc's Vulkan layer load when the launcher\n"
  "    // does not pass the environment through to the game process.\n"
  "    if (env::getEnvVar(\"SWTOR_DOC\") == \"1\"\n"
  "     || GetFileAttributesW(L\"D:\\\\dxvk-logs\\\\renderdoc.on\") != INVALID_FILE_ATTRIBUTES)\n"
  "      SetEnvironmentVariableW(L\"ENABLE_VULKAN_RENDERDOC_CAPTURE\", L\"1\");\n"
  "#endif\n\n"
)
io.open(p, "w", encoding="utf-8", newline="").write(s.replace(anchor, patch + anchor))
PY
git -c user.name=probe -c user.email=probe@localhost commit --quiet -am "probe: enable RenderDoc layer from a marker file"
git diff --stat "$BASE" HEAD
echo "DESCRIBE=$(git describe --dirty=+)"
echo "COMMIT=$(git rev-parse HEAD)"

rm -rf "$OUT"
./package-release.sh probe "$OUT" --no-package --64-only > "$WORK/build-probe.log" 2>&1 || { tail -40 "$WORK/build-probe.log"; exit 1; }
tail -3 "$WORK/build-probe.log"
find "$OUT" -name d3d9.dll -exec sha256sum {} \; -exec ls -l {} \;
