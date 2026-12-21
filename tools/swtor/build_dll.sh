#!/usr/bin/env bash
# Builds an x64 d3d9.dll of a committed ref in the WSL ext4 clone and stages it for
# swap_dll.py adopt. Builds only ever contain committed code: the clone fetches from
# the Windows repo first and refuses to build a dirty or half-checked-out tree.
#
#   bash build_dll.sh <ref> <release|debugoptimized> <outname> [--expect-describe TEXT]
#
# env: SWTOR_BUILD_CLONE (default ~/dxvk-swtor-build), SWTOR_BUILD_OUT (default
# ~/dxvk-out), SWTOR_INCOMING (default /mnt/d/dxvk-swtor-data/builds/incoming)
set -euo pipefail

if [ $# -lt 3 ]; then
  echo "usage: $0 <ref> <release|debugoptimized> <outname> [--expect-describe TEXT]" >&2
  exit 2
fi
REF=$1
KIND=$2
NAME=$3
shift 3
EXPECT_DESCRIBE=
while [ $# -gt 0 ]; do
  case "$1" in
    --expect-describe) EXPECT_DESCRIBE=${2:?--expect-describe needs a value}; shift 2 ;;
    *) echo "unrecognized option: $1" >&2; exit 2 ;;
  esac
done
case "$KIND" in release|debugoptimized) ;; *) echo "kind must be release or debugoptimized" >&2; exit 2 ;; esac

CLONE=${SWTOR_BUILD_CLONE:-$HOME/dxvk-swtor-build}
OUT=${SWTOR_BUILD_OUT:-$HOME/dxvk-out}
INCOMING=${SWTOR_INCOMING:-/mnt/d/dxvk-swtor-data/builds/incoming}
DEST=$OUT/dxvk-$NAME

mkdir -p "$OUT/logs"
exec > >(tee -a "$OUT/logs/$NAME.log") 2>&1
START=$(date +%s)
echo "== build_dll.sh $REF $KIND $NAME (expect-describe: ${EXPECT_DESCRIBE:-none})"

if [ -e "$DEST" ]; then
  echo "FAIL: $DEST already exists; remove it (and $OUT/build.$NAME) before retrying" >&2
  exit 1
fi

cd "$CLONE"
git fetch origin --tags
git checkout --quiet --detach "$REF"
git submodule update --init --recursive

# The five unmodified-build checks. The first failure stops the build.
DESCRIBE=$(git describe --dirty=+)
if [ -n "$EXPECT_DESCRIBE" ] && [ "$DESCRIBE" != "$EXPECT_DESCRIBE" ]; then
  echo "FAIL check 1: git describe is '$DESCRIBE', expected '$EXPECT_DESCRIBE'" >&2
  exit 1
fi
echo "check 1 ok: describe = $DESCRIBE"

# Meson leaves this lock file in the tree after any build; it is not source.
rm -f subprojects/.wraplock
if [ -n "$(git status --porcelain)" ]; then
  echo "FAIL check 2: working tree is not clean" >&2
  git status --short >&2
  exit 1
fi
echo "check 2 ok: git status --porcelain is empty"

SUBMODULES=$(git submodule status --recursive)
if printf '%s\n' "$SUBMODULES" | grep -q '^[+U-]'; then
  echo "FAIL check 3: submodules are not at the pinned commits" >&2
  printf '%s\n' "$SUBMODULES" >&2
  exit 1
fi
echo "check 3 ok: submodules at their pins"

CR=$(grep -c $'\r' package-release.sh || true)
if [ "$CR" != "0" ]; then
  echo "FAIL check 4: package-release.sh contains $CR CR line(s)" >&2
  exit 1
fi
echo "check 4 ok: grep -c CR package-release.sh = $CR"

if ! x86_64-w64-mingw32-g++ -v 2>&1 | grep -q 'Thread model: posix'; then
  echo "FAIL check 5: x86_64-w64-mingw32-g++ is not the posix thread model" >&2
  exit 1
fi
echo "check 5 ok: Thread model: posix"

if [ "$KIND" = release ]; then
  CMD="bash ./package-release.sh $NAME $OUT --no-package --64-only"
  echo "+ $CMD"
  bash ./package-release.sh "$NAME" "$OUT" --no-package --64-only
  BUILDTYPE=release
else
  CMD="meson setup --cross-file build-win64.txt --buildtype debugoptimized --prefix $DEST --bindir x64 --libdir x64 -Db_ndebug=if-release -Dbuild_id=true $OUT/build.$NAME"
  echo "+ $CMD"
  meson setup --cross-file build-win64.txt --buildtype debugoptimized \
    --prefix "$DEST" --bindir x64 --libdir x64 \
    -Db_ndebug=if-release -Dbuild_id=true "$OUT/build.$NAME"
  echo "+ meson install -C $OUT/build.$NAME --skip-subprojects"
  meson install -C "$OUT/build.$NAME" --skip-subprojects
  CMD="$CMD && meson install -C $OUT/build.$NAME --skip-subprojects"
  BUILDTYPE=debugoptimized
fi

DLL=$DEST/x64/d3d9.dll
[ -f "$DLL" ] || { echo "FAIL: $DLL was not produced" >&2; exit 1; }

# "x86_64 gcc 13.0.0" is the form the DLL prints in its own log (DXVK_TARGET DXVK_COMPILER version).
COMPILER_VER=$(grep -m1 'C++ compiler for the host machine' "$OUT/logs/$NAME.log" | sed -n 's/.*(gcc \([0-9.]*\) .*/\1/p')
SHA=$(sha256sum "$DLL" | cut -d' ' -f1)
SIZE=$(stat -c %s "$DLL")
DURATION=$(( $(date +%s) - START ))

export B_REF=$REF B_COMMIT=$(git rev-parse HEAD) B_DESCRIBE=$DESCRIBE B_SUBS=$SUBMODULES
export B_CC=$(x86_64-w64-mingw32-g++ --version | head -1) B_MESON=$(meson --version) B_NINJA=$(ninja --version)
export B_KIND=$BUILDTYPE B_CMD=$CMD B_SHA=$SHA B_SIZE=$SIZE B_DUR=$DURATION B_CCV=$COMPILER_VER
python3 - "$DEST/x64/build-info.json" <<'PY'
import datetime, json, os, sys
e = os.environ
info = {
  "ref": e["B_REF"],
  "commit": e["B_COMMIT"],
  "describe": e["B_DESCRIBE"],
  "submodules": e["B_SUBS"].splitlines(),
  "compiler": e["B_CC"],
  "meson": e["B_MESON"],
  "ninja": e["B_NINJA"],
  "buildtype": e["B_KIND"],
  "command": e["B_CMD"],
  "sha256": e["B_SHA"],
  "size": int(e["B_SIZE"]),
  "duration_s": int(e["B_DUR"]),
  "built_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
  "expect_log": {"DXVK": e["B_DESCRIBE"], "Build": "x86_64 gcc " + e["B_CCV"]},
}
with open(sys.argv[1], "w", newline="\n") as f:
  json.dump(info, f, indent=2)
  f.write("\n")
PY

mkdir -p "$INCOMING/$NAME"
cp "$DLL" "$DEST/x64/build-info.json" "$INCOMING/$NAME/"
echo "staged: $INCOMING/$NAME  sha256=$SHA size=$SIZE duration=${DURATION}s"
