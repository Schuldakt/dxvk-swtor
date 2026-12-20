#!/usr/bin/env python3
"""Hash-checked swap of d3d9.dll and dxvk.conf in SWTOR's retailclient folder.

Plan 01-01 of the SWTOR DXVK fork. The author runs the mutating commands
(use, native, conf). The agent only runs init, adopt, status, --dry-run and
selftest, and never writes into the game folder (D-19).

Rules this tool enforces:
  - every DLL or conf copied into the game folder comes from the builds folder
    and is checked against the sha256 in builds/manifest.json before and after
    the copy;
  - only the exact names d3d9.dll and dxvk.conf in the game folder are ever
    written or removed, and only when the file already there is managed (its
    sha256 is in the manifest) or absent; *.bak files are never touched;
  - nothing changes while swtor.exe, swtor_RC2.exe or launcher.exe runs,
    because a loaded DLL cannot be replaced safely;
  - exit code 0 on success, 2 on a refusal (the reason is printed).

Standard library only and standalone, so it runs as
  python -I tools/swtor/swap_dll.py <command>
"""
import argparse
import contextlib
import csv
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

DEFAULT_DATA_ROOT = r"D:\dxvk-swtor-data"
DEFAULT_GAME_DIR = r"D:\Star Wars - The Old Republic\swtor\retailclient"
ENV_DATA_ROOT = "SWTOR_DATA_ROOT"
ENV_GAME_DIR = "SWTOR_RETAILCLIENT"

# Image names whose presence means the game folder must not be touched.
GAME_PROCESSES = ("swtor.exe", "swtor_RC2.exe", "launcher.exe")
DLL_NAME = "d3d9.dll"
CONF_NAME = "dxvk.conf"
SCHEMA = 1
EXIT_OK = 0
EXIT_REFUSED = 2

EVIDENCE_DIRS = ("base01", "captures/inbox", "captures", "sessions", "screenshots", "clips", "nip")
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
# Windows treats these as devices, so they cannot be folder names.
RESERVED_NAMES = frozenset(
  ["con", "prn", "aux", "nul"]
  + ["com%d" % i for i in range(1, 10)]
  + ["lpt%d" % i for i in range(1, 10)])
# DXVK's conf parser would skip the first line of a file that starts with a BOM.
BOM = b"\xef\xbb\xbf"


class Refusal(Exception):
  """A safety rule says no. The message is printed to the author as the reason."""


class Ctx(object):
  """Everything a command needs, so the selftest can swap in fakes."""

  def __init__(self, data_root, game_dir, dry_run, list_processes, conf_src, now):
    self.data_root = Path(data_root)
    self.game_dir = Path(game_dir)
    self.dry_run = dry_run
    self.list_processes = list_processes
    self.conf_src = Path(conf_src)
    self.now = now

  @property
  def builds(self):
    return self.data_root / "builds"

  @property
  def manifest_path(self):
    return self.builds / "manifest.json"

  @property
  def swap_log(self):
    return self.builds / "swap-log.txt"

  @property
  def game_dll(self):
    return self.game_dir / DLL_NAME

  @property
  def game_conf(self):
    return self.game_dir / CONF_NAME


def sha256_file(path):
  digest = hashlib.sha256()
  with open(str(path), "rb") as handle:
    while True:
      chunk = handle.read(1 << 20)
      if not chunk:
        break
      digest.update(chunk)
  return digest.hexdigest()


def sha256_bytes(data):
  return hashlib.sha256(data).hexdigest()


def utc_now():
  return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def settings_lines(text):
  """Non-empty lines that are not comments: what DXVK actually reads."""
  lines = []
  for line in text.replace("\r\n", "\n").split("\n"):
    line = line.strip()
    if line and not line.startswith("#"):
      lines.append(line)
  return lines


def list_running_images():
  """Lower-case image names of all running processes, from `tasklist`.

  An empty answer is treated as a failure: a process check that silently sees
  nothing would let a swap happen while the game runs.
  """
  proc = subprocess.run(
    ["tasklist", "/fo", "csv", "/nh"],
    stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, check=False)
  if proc.returncode != 0:
    raise OSError("tasklist exited with %d: %s" % (
      proc.returncode, proc.stderr.decode("utf-8", "replace").strip()))
  names = set()
  for row in csv.reader(io.StringIO(proc.stdout.decode("utf-8", "replace"))):
    if row and row[0].strip():
      names.add(row[0].strip().lower())
  if not names:
    raise OSError("tasklist returned no processes")
  return names


def log_action(ctx, action, name, sha, result):
  """Append one tab-separated line to builds/swap-log.txt. Never on a dry run."""
  if ctx.dry_run or not ctx.builds.is_dir():
    return
  fields = [ctx.now(), action, name or "-", sha or "-", result]
  line = "\t".join(" ".join(str(field).split()) for field in fields)
  try:
    with open(str(ctx.swap_log), "a", encoding="utf-8", newline="\n") as handle:
      handle.write(line + "\n")
  except OSError as err:
    print("WARNING: could not append to %s: %s" % (ctx.swap_log, err), file=sys.stderr)


def refuse(ctx, args, reason):
  print("REFUSED: %s" % reason, file=sys.stderr)
  if args.command != "status":
    name = getattr(args, "name", None) or getattr(args, "which", None)
    log_action(ctx, args.command, name, None, "refused: %s" % reason)
  return EXIT_REFUSED


# ---------------------------------------------------------------------------
# Manifest, file state and the guards every mutating command shares
# ---------------------------------------------------------------------------

def load_manifest(ctx, required=True):
  """Read builds/manifest.json. Returns None when it is absent and required is False."""
  path = ctx.manifest_path
  if not path.is_file():
    if required:
      raise Refusal("no manifest at %s; run `swap_dll.py init` first" % path)
    return None
  try:
    with open(str(path), "r", encoding="utf-8") as handle:
      data = json.load(handle)
  except (OSError, ValueError) as err:
    raise Refusal("manifest %s is unreadable: %s" % (path, err))
  if (not isinstance(data, dict) or data.get("schema") != SCHEMA
      or not isinstance(data.get("dlls"), dict) or not isinstance(data.get("confs"), dict)):
    raise Refusal("manifest %s does not follow schema %d" % (path, SCHEMA))
  return data


def save_manifest(ctx, manifest):
  """Write through a temp file, so a crash cannot leave half a manifest behind."""
  tmp = ctx.builds / "manifest.json.tmp"
  with open(str(tmp), "w", encoding="utf-8", newline="\n") as handle:
    handle.write(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
  os.replace(str(tmp), str(ctx.manifest_path))


class FileState(object):
  """What sits at a managed name in the game folder."""

  def __init__(self, state, name=None, sha256=None, size=None, note=""):
    self.state = state  # "absent", "managed" or "unmanaged"
    self.name = name
    self.sha256 = sha256
    self.size = size
    self.note = note


def inspect_file(path, manifest, section):
  """Absent, managed (its sha256 is in the manifest section) or unmanaged."""
  if path.is_symlink():
    return FileState("unmanaged", note="it is a symbolic link")
  if not path.exists():
    return FileState("absent")
  if not path.is_file():
    return FileState("unmanaged", note="it is not a regular file")
  sha = sha256_file(path)
  name = None
  if manifest is not None:
    for key, entry in manifest[section].items():
      if entry.get("sha256") == sha:
        name = key
        break
  return FileState("managed" if name else "unmanaged", name, sha, path.stat().st_size)


def describe_unmanaged(current):
  return current.note or "sha256 %s" % current.sha256


def check_processes(ctx):
  """Returns (running, error): the watched image names that run, or why that is unknown."""
  try:
    images = set(str(name).lower() for name in ctx.list_processes())
  except Exception as err:  # any failure means "unknown", which mutating commands treat as unsafe
    return [], (str(err) or err.__class__.__name__)
  return [name for name in GAME_PROCESSES if name.lower() in images], None


def require_game_ready(ctx):
  """Guard of use, native and conf: the right folder, and the game closed.

  A running game is the one condition that closing the game fixes. A real run
  refuses; a dry run returns it as a note, so the preview still shows the plan.
  """
  if not ctx.game_dir.is_dir():
    raise Refusal("game folder not found: %s" % ctx.game_dir)
  if not (ctx.game_dir / "swtor.exe").is_file():
    raise Refusal("swtor.exe is not in %s, so this is not the retailclient folder" % ctx.game_dir)
  running, error = check_processes(ctx)
  if error:
    problem = "could not check whether the game is running (%s); not touching the game folder" % error
  elif running:
    problem = ("still running: %s; close the game and the launcher first, a loaded DLL cannot be replaced"
               % ", ".join(running))
  else:
    return []
  if ctx.dry_run:
    return ["a real run would be refused right now: %s" % problem]
  raise Refusal(problem)


def manifest_source(ctx, entry, label):
  """The builds-folder file behind a manifest entry, after checking its sha256 and size."""
  raw = str(entry.get("path", ""))
  rel = PurePosixPath(raw)
  if (not rel.parts or rel.is_absolute()
      or any(part == ".." or "\\" in part or ":" in part for part in rel.parts)):
    raise Refusal("manifest path %r for %s must be relative and stay inside the builds folder" % (raw, label))
  src = ctx.builds.joinpath(*rel.parts)
  if not src.is_file():
    raise Refusal("%s is missing; it is the manifest source for %s" % (src, label))
  size = entry.get("size")
  if sha256_file(src) != entry.get("sha256") or (size is not None and src.stat().st_size != size):
    raise Refusal("%s does not match the manifest sha256 for %s; the copy in the builds folder "
                  "changed or is damaged" % (src, label))
  return src


def copy_verified(src, dst, sha, previous_sha):
  """Copy src over dst and prove the result has the expected sha256.

  A failed copy that left something new at dst is removed again, so the next
  command sees "absent" instead of an unmanaged file. If dst still holds what
  it held before (previous_sha), it is left alone.
  """
  failure = None
  try:
    shutil.copyfile(str(src), str(dst))
  except OSError as err:
    failure = err
  try:
    got = sha256_file(dst) if dst.is_file() else None
  except OSError:
    got = None
  if failure is None and got == sha:
    return
  if got is not None and got != previous_sha:
    try:
      dst.unlink()
    except OSError:
      pass
  raise Refusal("copying to %s failed (%s); check that file before launching the game"
                % (dst, failure or "sha256 mismatch after the copy"))


# ---------------------------------------------------------------------------
# status
# ---------------------------------------------------------------------------

def status_lines(ctx, manifest):
  out = []
  game = ctx.game_dir
  if not game.is_dir():
    out.append("game dir   : %s  (NOT FOUND)" % game)
  else:
    exe = "present" if (game / "swtor.exe").is_file() else "MISSING"
    out.append("game dir   : %s  (swtor.exe %s)" % (game, exe))
  running, error = check_processes(ctx)
  if error:
    out.append("processes  : unknown (%s)" % error)
  else:
    out.append("processes  : " + ", ".join(
      "%s %s" % (name, "RUNNING" if name in running else "not running") for name in GAME_PROCESSES))
  if manifest is None:
    out.append("manifest   : MISSING at %s (run: swap_dll.py init)" % ctx.manifest_path)
  else:
    out.append("manifest   : %s  (%d DLLs, %d confs)" % (ctx.manifest_path, len(manifest["dlls"]), len(manifest["confs"])))

  dll = inspect_file(ctx.game_dll, manifest, "dlls")
  if dll.state == "absent":
    out.append("d3d9.dll   : absent (native)")
  elif dll.state == "managed":
    out.append("d3d9.dll   : %s (managed), %s bytes" % (dll.name, format(dll.size, ",")))
    out.append("             sha256 %s" % dll.sha256)
  else:
    out.append("d3d9.dll   : UNMANAGED, not in the manifest (%s)" % describe_unmanaged(dll))
    if dll.sha256:
      out.append("             %s bytes" % format(dll.size, ","))

  conf = inspect_file(ctx.game_conf, manifest, "confs")
  if conf.state == "absent":
    out.append("dxvk.conf  : absent")
  elif conf.state == "managed":
    out.append("dxvk.conf  : %s (managed)" % conf.name)
    out.append("             sha256 %s" % conf.sha256)
    out.extend("             %s" % line for line in manifest["confs"][conf.name].get("lines", []))
  else:
    out.append("dxvk.conf  : UNMANAGED, not in the manifest (%s)" % describe_unmanaged(conf))
    if conf.sha256:
      text = ctx.game_conf.read_bytes().decode("utf-8", "replace")
      out.extend("             %s" % line for line in settings_lines(text)[:8])

  if dll.state == "absent":
    out.append("next launch: native Direct3D 9, so no DXVK lines in the log and dxvk.conf is ignored")
  elif dll.state == "managed":
    expected = manifest["dlls"][dll.name].get("expect_log") or {}
    out.append("next launch: log should show   DXVK: %s   |   Build: %s"
               % (expected.get("DXVK", "?"), expected.get("Build", "?")))
    if conf.state != "absent":
      out.append("             and the line: Found config file: dxvk.conf")
  else:
    out.append("next launch: UNKNOWN, the d3d9.dll in the game folder is not in the manifest")
  return out


def print_status(ctx, heading=None):
  manifest = load_manifest(ctx, required=False)
  if heading:
    print(heading)
  print("\n".join(status_lines(ctx, manifest)))


def cmd_status(ctx, args):
  print_status(ctx)
  return EXIT_OK


# ---------------------------------------------------------------------------
# init and adopt (the agent may run these; they only touch the data root)
# ---------------------------------------------------------------------------

def valid_name(name):
  return bool(NAME_RE.match(name)) and name.split(".")[0].lower() not in RESERVED_NAMES


def conf_templates(ctx):
  """name -> bytes of every conf template. CRLF becomes LF so git's autocrlf cannot change a hash."""
  if not ctx.conf_src.is_dir():
    raise Refusal("conf template folder not found: %s" % ctx.conf_src)
  found = {}
  for path in sorted(ctx.conf_src.glob("*.conf")):
    if not NAME_RE.match(path.stem):
      raise Refusal("conf template name %r is not a plain name" % path.name)
    raw = path.read_bytes()
    if raw.startswith(BOM):
      raise Refusal("%s starts with a UTF-8 byte order mark, which makes DXVK skip its first line" % path)
    found[path.stem] = raw.replace(b"\r\n", b"\n")
  if not found:
    raise Refusal("no *.conf templates in %s" % ctx.conf_src)
  return found


def cmd_init(ctx, args):
  templates = conf_templates(ctx)
  manifest = load_manifest(ctx, required=False)
  fresh = manifest is None
  if fresh:
    manifest = {"schema": SCHEMA, "dlls": {}, "confs": {}}
  conf_dir = ctx.builds / "conf"
  folders = [conf_dir] + [ctx.data_root / "evidence" / "phase01" / Path(*sub.split("/")) for sub in EVIDENCE_DIRS]
  todo = ["create folder %s" % folder for folder in folders if not folder.is_dir()]
  copies = []   # (destination, bytes)
  records = {}  # conf name -> manifest entry
  # Decide everything before changing anything, so a refusal leaves no half-done state.
  for name, data in sorted(templates.items()):
    sha = sha256_bytes(data)
    entry = manifest["confs"].get(name)
    if entry is not None and entry.get("sha256") != sha:
      raise Refusal("conf %s differs from its manifest entry (manifest %s, template %s); init never overwrites a conf"
                    % (name, entry.get("sha256"), sha))
    dest = conf_dir / (name + ".conf")
    if dest.exists():
      if sha256_file(dest) != sha:
        raise Refusal("%s already exists and differs from the template; init never overwrites a conf" % dest)
    else:
      copies.append((dest, data))
      todo.append("copy conf %s to %s" % (name, dest))
    if entry is None:
      records[name] = {
        "path": "conf/%s.conf" % name,
        "sha256": sha,
        "lines": settings_lines(data.decode("utf-8", "replace")),
      }
      todo.append("record conf %s in the manifest" % name)
  if fresh:
    todo.append("create the manifest %s" % ctx.manifest_path)
  if not todo:
    print("init: nothing to do; the folders, conf copies and manifest are already in place.")
    log_action(ctx, "init", None, None, "noop")
    return EXIT_OK
  if ctx.dry_run:
    print("DRY RUN: init would:")
    for item in todo:
      print("  - %s" % item)
    print("Nothing was changed.")
    return EXIT_OK
  for folder in folders:
    folder.mkdir(parents=True, exist_ok=True)
  for dest, data in copies:
    dest.write_bytes(data)
    if sha256_file(dest) != sha256_bytes(data):
      raise Refusal("the copy at %s does not match its template" % dest)
  manifest["confs"].update(records)
  manifest["confs"] = dict(sorted(manifest["confs"].items()))
  save_manifest(ctx, manifest)
  log_action(ctx, "init", None, None, "ok")
  print("init: done.")
  for item in todo:
    print("  - %s" % item)
  return EXIT_OK


def cmd_adopt(ctx, args):
  name = args.name
  if not valid_name(name):
    raise Refusal("%r is not a usable DLL name; use letters, digits, '.', '_' and '-', "
                  "starting with a letter or digit" % name)
  expected = args.expect_sha256.strip().lower()
  if not SHA_RE.match(expected):
    raise Refusal("--expect-sha256 must be 64 hex digits")
  src = Path(args.file)
  if not src.is_file():
    raise Refusal("file not found: %s" % src)
  manifest = load_manifest(ctx)
  actual = sha256_file(src)
  if actual != expected:
    raise Refusal("sha256 of %s is %s but --expect-sha256 says %s; not adopting" % (src, actual, expected))
  size = src.stat().st_size
  existing = manifest["dlls"].get(name)
  if existing is not None and existing.get("sha256") != actual:
    raise Refusal("%s is already adopted with a different sha256 (%s); pick a new name" % (name, existing.get("sha256")))
  for key, entry in manifest["dlls"].items():
    if key != name and entry.get("sha256") == actual:
      raise Refusal("this file is already adopted as %r; one hash is never stored under two names" % key)
  dest_dir = ctx.builds / name
  dest = dest_dir / DLL_NAME
  if existing is not None and dest.is_file() and sha256_file(dest) == actual:
    print("adopt: %s is already adopted with this hash; nothing to do." % name)
    log_action(ctx, "adopt", name, actual, "noop: already adopted")
    return EXIT_OK
  if ctx.dry_run:
    print("DRY RUN: would copy %s to %s (sha256 %s, %d bytes) and %s the manifest entry %s. Nothing was changed."
          % (src, dest, actual, size, "keep" if existing else "add", name))
    return EXIT_OK
  dest_dir.mkdir(parents=True, exist_ok=True)
  shutil.copyfile(str(src), str(dest))
  if sha256_file(dest) != actual:
    dest.unlink()
    raise Refusal("the copy at %s did not match sha256 %s and was removed" % (dest, actual))
  info = src.parent / "build-info.json"
  if info.is_file():
    shutil.copyfile(str(info), str(dest_dir / "build-info.json"))
  if existing is None:
    manifest["dlls"][name] = {
      "path": "%s/%s" % (name, DLL_NAME),
      "sha256": actual,
      "size": size,
      "source": args.source or "adopted by swap_dll.py, no source given",
      "expect_log": {"DXVK": args.expect_dxvk, "Build": args.expect_build},
      "added_utc": ctx.now(),
    }
    save_manifest(ctx, manifest)
  log_action(ctx, "adopt", name, actual, "ok")
  print("adopt: %s stored at %s" % (name, dest))
  print("  sha256 %s, %s bytes" % (actual, format(size, ",")))
  print("  expected log lines: DXVK: %s | Build: %s" % (args.expect_dxvk, args.expect_build))
  return EXIT_OK


# ---------------------------------------------------------------------------
# use, native and conf (the author runs these; they write the game folder)
# ---------------------------------------------------------------------------

def finish(ctx, notes=()):
  for note in notes:
    print("NOTE: %s" % note)
  print()
  print_status(ctx, heading="Current state (dry run, nothing changed):" if ctx.dry_run else None)
  return EXIT_OK


def cmd_use(ctx, args):
  manifest = load_manifest(ctx)
  name = args.name
  entry = manifest["dlls"].get(name)
  if entry is None:
    known = ", ".join(sorted(manifest["dlls"])) or "none yet, adopt one first"
    raise Refusal("unknown DLL name %r; known names: %s" % (name, known))
  notes = require_game_ready(ctx)
  current = inspect_file(ctx.game_dll, manifest, "dlls")
  if current.state == "unmanaged":
    raise Refusal("the d3d9.dll in the game folder is not in the manifest (%s); not replacing it. "
                  "Move it away yourself, or adopt it first if it is a build worth keeping"
                  % describe_unmanaged(current))
  src = manifest_source(ctx, entry, "DLL " + name)
  if current.state == "managed" and current.sha256 == entry["sha256"]:
    print("d3d9.dll is already %s; nothing to do." % name)
    log_action(ctx, "use", name, entry["sha256"], "noop: already active")
  elif ctx.dry_run:
    action = "replace the managed %s with %s" % (current.name, name) if current.state == "managed" else "install %s" % name
    print("DRY RUN: would %s: copy %s to %s (sha256 %s). Nothing was changed."
          % (action, src, ctx.game_dll, entry["sha256"]))
  else:
    copy_verified(src, ctx.game_dll, entry["sha256"], current.sha256)
    log_action(ctx, "use", name, entry["sha256"], "ok")
    print("d3d9.dll is now %s." % name)
  return finish(ctx, notes)


def cmd_native(ctx, args):
  manifest = load_manifest(ctx, required=False)
  notes = require_game_ready(ctx)
  current = inspect_file(ctx.game_dll, manifest, "dlls")
  if current.state == "unmanaged":
    raise Refusal("the d3d9.dll in the game folder is not in the manifest (%s); not deleting it"
                  % describe_unmanaged(current))
  if current.state == "absent":
    print("There is no d3d9.dll in the game folder; already native.")
    log_action(ctx, "native", None, None, "noop: already native")
  elif ctx.dry_run:
    print("DRY RUN: would remove the managed %s (sha256 %s) from %s. Nothing was changed."
          % (current.name, current.sha256, ctx.game_dll))
  else:
    ctx.game_dll.unlink()
    if ctx.game_dll.exists():
      raise Refusal("%s is still there after the delete" % ctx.game_dll)
    log_action(ctx, "native", current.name, current.sha256, "ok: removed")
    print("Removed the managed d3d9.dll (%s); the next launch is native Direct3D 9." % current.name)
  return finish(ctx, notes)


def cmd_conf(ctx, args):
  which = args.which
  manifest = load_manifest(ctx, required=(which != "none"))
  notes = require_game_ready(ctx)
  current = inspect_file(ctx.game_conf, manifest, "confs")
  if current.state == "unmanaged":
    raise Refusal("the dxvk.conf in the game folder is not in the manifest (%s); not touching it. "
                  "Move it away yourself first" % describe_unmanaged(current))
  if which == "none":
    if current.state == "absent":
      print("There is no dxvk.conf in the game folder; nothing to remove.")
      log_action(ctx, "conf", "none", None, "noop: already absent")
    elif ctx.dry_run:
      print("DRY RUN: would remove the managed conf %s (sha256 %s) from %s. Nothing was changed."
            % (current.name, current.sha256, ctx.game_conf))
    else:
      ctx.game_conf.unlink()
      if ctx.game_conf.exists():
        raise Refusal("%s is still there after the delete" % ctx.game_conf)
      log_action(ctx, "conf", "none", current.sha256, "ok: removed")
      print("Removed the managed dxvk.conf (%s)." % current.name)
    return finish(ctx, notes)
  entry = manifest["confs"].get(which)
  if entry is None:
    raise Refusal("conf %s is not in the manifest; run `swap_dll.py init`" % which)
  src = manifest_source(ctx, entry, "conf " + which)
  if current.state == "managed" and current.sha256 == entry["sha256"]:
    print("dxvk.conf is already conf %s; nothing to do." % which)
    log_action(ctx, "conf", which, entry["sha256"], "noop: already active")
  elif ctx.dry_run:
    print("DRY RUN: would copy %s to %s (sha256 %s). Nothing was changed." % (src, ctx.game_conf, entry["sha256"]))
  else:
    copy_verified(src, ctx.game_conf, entry["sha256"], current.sha256)
    log_action(ctx, "conf", which, entry["sha256"], "ok")
    print("dxvk.conf is now conf %s." % which)
  return finish(ctx, notes)


COMMANDS = {
  "init": cmd_init,
  "adopt": cmd_adopt,
  "status": cmd_status,
  "use": cmd_use,
  "native": cmd_native,
  "conf": cmd_conf,
}


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------

EPILOG = """\
examples:
  python -I tools/swtor/swap_dll.py status
  python -I tools/swtor/swap_dll.py --dry-run use official-3.2.1
  python -I tools/swtor/swap_dll.py use official-3.2.1
  python -I tools/swtor/swap_dll.py conf B
  python -I tools/swtor/swap_dll.py native

exit code 0 on success, 2 on a refusal (the reason is printed to stderr).
"""


def build_parser():
  # The three global flags are also accepted after the subcommand. The
  # subparser copies default to SUPPRESS so they never overwrite a value that
  # was given before the subcommand.
  common = argparse.ArgumentParser(add_help=False)
  common.add_argument("--data-root", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
  common.add_argument("--game-dir", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
  common.add_argument("--dry-run", action="store_true", default=argparse.SUPPRESS, help=argparse.SUPPRESS)

  parser = argparse.ArgumentParser(
    prog="swap_dll.py",
    description="Hash-checked swap of d3d9.dll and dxvk.conf in SWTOR's retailclient folder.",
    epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
  parser.add_argument(
    "--data-root", default=None, metavar="DIR",
    help="folder holding builds and evidence (env %s, default %s)" % (ENV_DATA_ROOT, DEFAULT_DATA_ROOT))
  parser.add_argument(
    "--game-dir", default=None, metavar="DIR",
    help="SWTOR retailclient folder (env %s, default %s)" % (ENV_GAME_DIR, DEFAULT_GAME_DIR))
  parser.add_argument("--dry-run", action="store_true", help="print what would happen and change nothing")

  sub = parser.add_subparsers(dest="command", metavar="command")
  sub.required = True
  sub.add_parser("init", parents=[common],
    help="create the data folders, copy the conf templates, start the manifest")
  adopt = sub.add_parser("adopt", parents=[common],
    help="hash a DLL, check it against the expected sha256 and add it to the manifest")
  adopt.add_argument("--name", required=True)
  adopt.add_argument("--file", required=True)
  adopt.add_argument("--expect-sha256", required=True)
  adopt.add_argument("--expect-dxvk", required=True)
  adopt.add_argument("--expect-build", required=True)
  adopt.add_argument("--source", default="")
  sub.add_parser("status", parents=[common],
    help="read-only: active DLL and conf, and the log lines to expect")
  use = sub.add_parser("use", parents=[common],
    help="copy a manifest DLL into the game folder (the author runs this)")
  use.add_argument("name")
  sub.add_parser("native", parents=[common],
    help="remove a managed d3d9.dll so the game runs native Direct3D 9 (the author runs this)")
  conf = sub.add_parser("conf", parents=[common],
    help="put conf B, C or R in place, or remove a managed dxvk.conf with none (the author runs this)")
  conf.add_argument("which", choices=["B", "C", "R", "none"])
  sub.add_parser("selftest", parents=[common],
    help="run the built-in checks against a throwaway folder")
  return parser


def pick(flag, env_name, default):
  """The flag wins, then the environment variable, then the built-in default."""
  if flag:
    return flag
  return os.environ.get(env_name) or default


def main(argv=None, list_processes=None, conf_src=None, now=None):
  args = build_parser().parse_args(argv)
  if args.command == "selftest":
    return cmd_selftest()
  ctx = Ctx(
    data_root=pick(args.data_root, ENV_DATA_ROOT, DEFAULT_DATA_ROOT),
    game_dir=pick(args.game_dir, ENV_GAME_DIR, DEFAULT_GAME_DIR),
    dry_run=args.dry_run,
    list_processes=list_processes or list_running_images,
    conf_src=conf_src or (Path(__file__).resolve().parent / "conf"),
    now=now or utc_now)
  try:
    return COMMANDS[args.command](ctx, args)
  except Refusal as err:
    return refuse(ctx, args, str(err))
  except OSError as err:
    return refuse(ctx, args, "file system error: %s" % err)


# ---------------------------------------------------------------------------
# Selftest. Everything runs against a throwaway data root and a fake game
# folder under the system temp folder; the real ones are never read or written.
# ---------------------------------------------------------------------------

def expect(condition, message):
  if not condition:
    raise AssertionError(message)


def why(code, out, err):
  return "exit %s; stdout: %s; stderr: %s" % (code, out.strip()[-300:], err.strip()[-300:])


def changed_names(before, after):
  return set(name for name in set(before) | set(after) if before.get(name) != after.get(name))


class Fixture(object):
  """Throwaway data root, fake game folder, conf templates and dummy DLLs."""

  def __init__(self, with_swtor_exe=True):
    self.root = Path(tempfile.mkdtemp(prefix="swap_dll_selftest_"))
    self.data = self.root / "data"
    self.game = self.root / "game"
    self.conf_src = self.root / "conf_src"
    self.processes = set()
    self.process_error = None
    here = os.path.normcase(os.path.abspath(str(self.root)))
    for real in (DEFAULT_DATA_ROOT, DEFAULT_GAME_DIR,
                 os.environ.get(ENV_DATA_ROOT), os.environ.get(ENV_GAME_DIR)):
      if real:
        real = os.path.normcase(os.path.abspath(real))
        if here == real or here.startswith(real + os.sep):
          raise RuntimeError("selftest folder %s lies inside the real folder %s" % (here, real))
    self.game.mkdir()
    self.conf_src.mkdir()
    if with_swtor_exe:
      (self.game / "swtor.exe").write_bytes(b"MZ dummy swtor.exe\n")
    (self.game / "d3d9.dll.bak").write_bytes(b"bak dll bytes \x00\x01\x02\n")
    (self.game / "dxvk.conf.bak").write_bytes(b"d3d9.forceSampleRateShading = True\n")
    # C.conf has CRLF endings on purpose: init must store it with LF endings.
    (self.conf_src / "B.conf").write_bytes(b"# B\nd3d9.samplerAnisotropy = 16\n")
    (self.conf_src / "C.conf").write_bytes(
      b"# C\r\nd3d9.samplerAnisotropy = 16\r\nd3d9.forceSampleRateShading = True\r\n")
    (self.conf_src / "R.conf").write_bytes(
      b"# R\nd3d9.samplerAnisotropy = 16\n"
      b"dxvk.enableDescriptorHeap = False\ndxvk.enableDescriptorBuffer = False\n")
    self.dll = {}
    for key, payload in (("a", b"MZ-dummy-A\n" * 400), ("b", b"MZ-dummy-B\n" * 700), ("c", b"MZ-dummy-C\n" * 300)):
      folder = self.root / key
      folder.mkdir()
      self.dll[key] = folder / "d3d9.dll"
      self.dll[key].write_bytes(payload)
    (self.root / "a" / "build-info.json").write_bytes(b'{"commit": "selftest"}\n')

  def __enter__(self):
    return self

  def __exit__(self, *exc_info):
    shutil.rmtree(str(self.root), ignore_errors=True)
    return False

  def _list_processes(self):
    if self.process_error:
      raise OSError(self.process_error)
    return set(self.processes)

  def run(self, argv, dry_run=False, flags=True):
    full = []
    if flags:
      full += ["--data-root", str(self.data), "--game-dir", str(self.game)]
    if dry_run:
      full.append("--dry-run")
    full += list(argv)
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
      try:
        code = main(full, list_processes=self._list_processes, conf_src=self.conf_src,
                    now=lambda: "2026-01-02T03:04:05Z")
      except SystemExit as stop:
        code = stop.code if isinstance(stop.code, int) else 2
    return code, out.getvalue(), err.getvalue()

  def adopt_argv(self, name, dll, sha=None, dxvk="3.2.1", build="x86_64 gcc 16.2.0"):
    return ["adopt", "--name", name, "--file", str(dll), "--expect-sha256", sha or sha256_file(dll),
            "--expect-dxvk", dxvk, "--expect-build", build, "--source", "selftest"]

  def ready(self):
    """init plus two adopted DLLs: official-3.2.1 and second-build."""
    for argv in (["init"],
                 self.adopt_argv("official-3.2.1", self.dll["a"]),
                 self.adopt_argv("second-build", self.dll["b"], dxvk="v3.2.1", build="x86_64 gcc 13.2.0")):
      code, out, err = self.run(argv)
      expect(code == 0, "setup %s failed: %s" % (argv[0], why(code, out, err)))
    return self

  def manifest(self):
    with open(str(self.data / "builds" / "manifest.json"), "r", encoding="utf-8") as handle:
      return json.load(handle)

  def snapshot(self):
    """name -> (sha256 or 'dir', mtime_ns) for every entry of the fake game folder."""
    state = {}
    for entry in sorted(self.game.iterdir()):
      state[entry.name] = (sha256_file(entry) if entry.is_file() else "dir", entry.stat().st_mtime_ns)
    return state


def t_init_creates_layout_and_records_confs():
  with Fixture() as fx:
    code, out, err = fx.run(["init"])
    expect(code == 0, "init exits 0: " + why(code, out, err))
    manifest = fx.manifest()
    expect(manifest["schema"] == 1 and manifest["dlls"] == {}, "a fresh manifest has schema 1 and no DLLs")
    expect(sorted(manifest["confs"]) == ["B", "C", "R"], "confs keys are exactly B, C, R")
    stored = (fx.data / "builds" / "conf" / "C.conf").read_bytes()
    expect(b"\r" not in stored, "a CRLF template is stored with LF endings")
    entry = manifest["confs"]["C"]
    expect(entry["sha256"] == sha256_bytes(stored), "conf sha256 matches the stored copy")
    expect(entry["path"] == "conf/C.conf", "conf path is relative to the builds folder")
    expect(entry["lines"] == ["d3d9.samplerAnisotropy = 16", "d3d9.forceSampleRateShading = True"],
           "conf lines are the settings lines")
    for sub in EVIDENCE_DIRS:
      expect((fx.data / "evidence" / "phase01" / Path(*sub.split("/"))).is_dir(), "evidence folder %s exists" % sub)


def t_init_is_idempotent_and_never_overwrites_a_conf():
  with Fixture() as fx:
    fx.run(["init"])
    manifest_path = fx.data / "builds" / "manifest.json"
    first = manifest_path.read_bytes()
    code, out, err = fx.run(["init"])
    expect(code == 0 and "nothing to do" in out, "a second init is a no-op: " + why(code, out, err))
    expect(manifest_path.read_bytes() == first, "a second init leaves the manifest bytes alone")
    (fx.conf_src / "B.conf").write_bytes(b"# B\nd3d9.samplerAnisotropy = 8\n")
    stored = (fx.data / "builds" / "conf" / "B.conf").read_bytes()
    code, out, err = fx.run(["init"])
    expect(code == 2 and "REFUSED" in err, "init refuses a changed template: " + why(code, out, err))
    expect(manifest_path.read_bytes() == first, "the refused init left the manifest alone")
    expect((fx.data / "builds" / "conf" / "B.conf").read_bytes() == stored, "the stored conf was not overwritten")
    # A lost copy is restored from the unchanged template, never from a changed one.
    lost = fx.data / "builds" / "conf" / "B.conf"
    lost.unlink()
    code, out, err = fx.run(["init"])
    expect(code == 2 and not lost.exists(), "init will not recreate a lost conf from a changed template: " + why(code, out, err))
    (fx.conf_src / "B.conf").write_bytes(b"# B\nd3d9.samplerAnisotropy = 16\n")
    code, out, err = fx.run(["init"])
    expect(code == 0 and lost.read_bytes() == stored, "init restores a lost conf copy from the unchanged template: " + why(code, out, err))
    expect(manifest_path.read_bytes() == first, "restoring the copy left the manifest alone")


def t_init_refuses_a_stray_conf_it_did_not_write():
  with Fixture() as fx:
    stray = fx.data / "builds" / "conf" / "B.conf"
    stray.parent.mkdir(parents=True)
    stray.write_bytes(b"# not from the template\n")
    code, out, err = fx.run(["init"])
    expect(code == 2 and "already exists" in err, "init refuses a conf it did not write: " + why(code, out, err))
    expect(stray.read_bytes() == b"# not from the template\n", "the stray conf was left alone")
    expect(not (fx.data / "builds" / "manifest.json").exists(), "the refused init wrote no manifest")


def t_adopt_rules():
  with Fixture() as fx:
    code, out, err = fx.run(fx.adopt_argv("official-3.2.1", fx.dll["a"]))
    expect(code == 2, "adopt before init is refused: " + why(code, out, err))
    fx.run(["init"])
    code, out, err = fx.run(fx.adopt_argv("official-3.2.1", fx.dll["a"], sha="0" * 64))
    expect(code == 2 and "sha256" in err, "adopt refuses a wrong expected hash: " + why(code, out, err))
    expect(not (fx.data / "builds" / "official-3.2.1").exists() and fx.manifest()["dlls"] == {},
           "a refused adopt stores nothing")
    code, out, err = fx.run(fx.adopt_argv("official-3.2.1", fx.dll["a"]))
    expect(code == 0, "adopt with the right hash works: " + why(code, out, err))
    entry = fx.manifest()["dlls"]["official-3.2.1"]
    expect(entry["sha256"] == sha256_file(fx.dll["a"]) and entry["size"] == fx.dll["a"].stat().st_size,
           "entry records sha256 and size")
    expect(entry["path"] == "official-3.2.1/d3d9.dll", "entry path is relative to the builds folder")
    expect(entry["expect_log"] == {"DXVK": "3.2.1", "Build": "x86_64 gcc 16.2.0"}, "entry records the expected log lines")
    expect(entry["source"] == "selftest" and entry["added_utc"] == "2026-01-02T03:04:05Z", "entry records source and time")
    stored = fx.data / "builds" / "official-3.2.1"
    expect(sha256_file(stored / "d3d9.dll") == entry["sha256"], "the stored copy has the manifest hash")
    expect((stored / "build-info.json").is_file(), "a build-info.json next to the file is copied too")
    manifest_bytes = (fx.data / "builds" / "manifest.json").read_bytes()
    code, out, err = fx.run(fx.adopt_argv("official-3.2.1", fx.dll["a"]))
    expect(code == 0 and "nothing to do" in out, "adopting the same file again is a no-op: " + why(code, out, err))
    expect((fx.data / "builds" / "manifest.json").read_bytes() == manifest_bytes, "the no-op left the manifest alone")
    code, out, err = fx.run(fx.adopt_argv("official-3.2.1", fx.dll["b"]))
    expect(code == 2, "an existing name with a different hash is refused: " + why(code, out, err))
    code, out, err = fx.run(fx.adopt_argv("alias", fx.dll["a"]))
    expect(code == 2 and "already adopted" in err, "one hash under two names is refused: " + why(code, out, err))
    for bad in ("..", "a/b", "a\\b", "con", ".hidden", "x" * 80):
      code, out, err = fx.run(fx.adopt_argv(bad, fx.dll["b"]))
      expect(code == 2, "unsafe name %r is refused: %s" % (bad, why(code, out, err)))
    expect(sorted(fx.manifest()["dlls"]) == ["official-3.2.1"], "refused adopts added nothing")


def t_use_creates_managed_dll_and_switches():
  with Fixture() as fx:
    fx.ready()
    before = fx.snapshot()
    code, out, err = fx.run(["use", "official-3.2.1"])
    expect(code == 0, "use exits 0: " + why(code, out, err))
    entry = fx.manifest()["dlls"]["official-3.2.1"]
    expect((fx.game / "d3d9.dll").is_file(), "d3d9.dll exists after use")
    expect(sha256_file(fx.game / "d3d9.dll") == entry["sha256"], "the game d3d9.dll has the manifest sha256")
    expect(entry["sha256"] in out and "DXVK: 3.2.1" in out and "Build: x86_64 gcc 16.2.0" in out,
           "use prints the sha256 and the log lines to expect: " + out)
    expect(changed_names(before, fx.snapshot()) == {"d3d9.dll"}, "only d3d9.dll changed")
    code, out, err = fx.run(["use", "second-build"])
    expect(code == 0 and sha256_file(fx.game / "d3d9.dll") == fx.manifest()["dlls"]["second-build"]["sha256"],
           "switching to another managed DLL replaces it: " + why(code, out, err))
    stamp = (fx.game / "d3d9.dll").stat().st_mtime_ns
    code, out, err = fx.run(["use", "second-build"])
    expect(code == 0 and "already" in out and (fx.game / "d3d9.dll").stat().st_mtime_ns == stamp,
           "asking for the active DLL is a no-op: " + why(code, out, err))


def t_use_refuses_unmanaged_dll():
  with Fixture() as fx:
    fx.ready()
    (fx.game / "d3d9.dll").write_bytes(b"someone else's d3d9.dll")
    before = fx.snapshot()
    code, out, err = fx.run(["use", "official-3.2.1"])
    expect(code == 2, "use refuses an unmanaged d3d9.dll: " + why(code, out, err))
    expect("not in the manifest" in err, "the refusal names the reason: " + err)
    expect(fx.snapshot() == before, "nothing changed in the game folder")


def t_use_refuses_tampered_source_and_unknown_name():
  with Fixture() as fx:
    fx.ready()
    code, out, err = fx.run(["use", "no-such-dll"])
    expect(code == 2 and "unknown DLL name" in err, "an unknown name is refused: " + why(code, out, err))
    stored = fx.data / "builds" / "official-3.2.1" / "d3d9.dll"
    stored.write_bytes(stored.read_bytes() + b"tampered")
    before = fx.snapshot()
    code, out, err = fx.run(["use", "official-3.2.1"])
    expect(code == 2 and "does not match" in err, "a changed builds copy is refused: " + why(code, out, err))
    expect(fx.snapshot() == before and not (fx.game / "d3d9.dll").exists(), "no DLL was copied")


def t_native_removes_only_managed_dll():
  with Fixture() as fx:
    fx.ready()
    code, out, err = fx.run(["native"])
    expect(code == 0 and "already native" in out, "native on a native folder is a no-op: " + why(code, out, err))
    fx.run(["use", "official-3.2.1"])
    before = fx.snapshot()
    code, out, err = fx.run(["native"])
    expect(code == 0 and not (fx.game / "d3d9.dll").exists(), "native removes a managed d3d9.dll: " + why(code, out, err))
    expect(changed_names(before, fx.snapshot()) == {"d3d9.dll"}, "only d3d9.dll changed")
    (fx.game / "d3d9.dll").write_bytes(b"unmanaged")
    before = fx.snapshot()
    code, out, err = fx.run(["native"])
    expect(code == 2 and fx.snapshot() == before, "native refuses to delete an unmanaged d3d9.dll: " + why(code, out, err))


def t_conf_writes_lines_and_none_removes_managed_conf():
  with Fixture() as fx:
    fx.ready()
    code, out, err = fx.run(["conf", "C"])
    expect(code == 0, "conf C exits 0: " + why(code, out, err))
    stored = (fx.data / "builds" / "conf" / "C.conf").read_bytes()
    expect((fx.game / "dxvk.conf").read_bytes() == stored, "dxvk.conf is a byte copy of the managed C.conf")
    expect(b"d3d9.forceSampleRateShading = True" in stored, "C carries the sample-rate shading line")
    expect(sha256_file(fx.game / "dxvk.conf") == fx.manifest()["confs"]["C"]["sha256"], "dxvk.conf has the manifest hash")
    code, out, err = fx.run(["conf", "B"])
    expect(code == 0 and (fx.game / "dxvk.conf").read_bytes() == (fx.data / "builds" / "conf" / "B.conf").read_bytes(),
           "conf B replaces conf C: " + why(code, out, err))
    code, out, err = fx.run(["conf", "none"])
    expect(code == 0 and not (fx.game / "dxvk.conf").exists(), "conf none removes a managed dxvk.conf: " + why(code, out, err))
    code, out, err = fx.run(["conf", "none"])
    expect(code == 0, "conf none with nothing there is a no-op: " + why(code, out, err))


def t_unmanaged_conf_blocks_conf_and_none():
  with Fixture() as fx:
    fx.ready()
    (fx.game / "dxvk.conf").write_bytes(b"d3d9.samplerAnisotropy = 4\n")
    before = fx.snapshot()
    for argv in (["conf", "C"], ["conf", "none"]):
      code, out, err = fx.run(argv)
      expect(code == 2 and "not in the manifest" in err, "%s is refused: %s" % (argv, why(code, out, err)))
      expect(fx.snapshot() == before, "%s changed nothing" % argv)


def t_bak_and_other_files_are_never_touched():
  with Fixture() as fx:
    fx.ready()
    (fx.game / "swtor.icb").write_bytes(b"unrelated game file")
    guarded = ["d3d9.dll.bak", "dxvk.conf.bak", "swtor.exe", "swtor.icb"]
    baseline = dict((n, ((fx.game / n).read_bytes(), (fx.game / n).stat().st_mtime_ns)) for n in guarded)
    steps = [["use", "official-3.2.1"], ["conf", "B"], ["conf", "C"], ["conf", "R"], ["use", "second-build"],
             ["use", "nope"], ["conf", "none"], ["native"], ["native"]]
    for argv in steps:
      fx.run(argv)
      for n in guarded:
        now = ((fx.game / n).read_bytes(), (fx.game / n).stat().st_mtime_ns)
        expect(now == baseline[n], "%s changed by %s" % (n, argv))
      expect(set(os.listdir(str(fx.game))) <= set(guarded) | {"d3d9.dll", "dxvk.conf"},
             "no other file appeared after %s" % argv)
    fx.processes = {"swtor.exe"}
    for argv in (["use", "official-3.2.1"], ["conf", "C"], ["native"]):
      fx.run(argv)
      for n in guarded:
        now = ((fx.game / n).read_bytes(), (fx.game / n).stat().st_mtime_ns)
        expect(now == baseline[n], "%s changed by %s with the game running" % (n, argv))


def t_running_game_blocks_every_mutation():
  for proc in ("swtor.exe", "swtor_RC2.exe", "launcher.exe", "SWTOR.EXE"):
    with Fixture() as fx:
      fx.ready()
      fx.run(["use", "official-3.2.1"])
      fx.run(["conf", "B"])
      fx.processes = {proc}
      before = fx.snapshot()
      for argv in (["use", "official-3.2.1"], ["use", "second-build"], ["native"], ["conf", "C"], ["conf", "none"]):
        code, out, err = fx.run(argv)
        expect(code == 2 and "still running" in err, "%s running blocks %s: %s" % (proc, argv, why(code, out, err)))
        expect(fx.snapshot() == before, "%s changed nothing while %s runs" % (argv, proc))
      code, out, err = fx.run(["status"])
      expect(code == 0 and "RUNNING" in out, "status still works while the game runs: " + why(code, out, err))


def t_process_check_failure_blocks_mutation():
  with Fixture() as fx:
    fx.ready()
    fx.process_error = "tasklist not found"
    before = fx.snapshot()
    code, out, err = fx.run(["use", "official-3.2.1"])
    expect(code == 2 and "could not check" in err, "an unknown process state refuses: " + why(code, out, err))
    expect(fx.snapshot() == before, "nothing changed")
    code, out, err = fx.run(["status"])
    expect(code == 0 and "unknown (tasklist not found)" in out, "status reports the unknown state: " + why(code, out, err))


def t_missing_swtor_exe_blocks_everything():
  with Fixture(with_swtor_exe=False) as fx:
    fx.ready()
    before = fx.snapshot()
    for argv in (["use", "official-3.2.1"], ["native"], ["conf", "C"], ["conf", "none"]):
      code, out, err = fx.run(argv)
      expect(code == 2 and "swtor.exe" in err, "%s needs swtor.exe in the folder: %s" % (argv, why(code, out, err)))
    expect(fx.snapshot() == before, "nothing changed")
    code, out, err = fx.run(["status"])
    expect(code == 0 and "swtor.exe MISSING" in out, "status says swtor.exe is missing: " + why(code, out, err))


def t_dry_run_changes_nothing():
  with Fixture() as fx:
    code, out, err = fx.run(["init"], dry_run=True)
    expect(code == 0 and "DRY RUN" in out and not fx.data.exists(), "a dry-run init creates nothing: " + why(code, out, err))
    fx.ready()
    fx.run(["use", "official-3.2.1"])
    fx.run(["conf", "B"])
    log = fx.data / "builds" / "swap-log.txt"
    manifest_path = fx.data / "builds" / "manifest.json"
    log_before, manifest_before, before = log.read_bytes(), manifest_path.read_bytes(), fx.snapshot()
    code, out, err = fx.run(["use", "second-build"], dry_run=True)
    entry = fx.manifest()["dlls"]["second-build"]
    expect(code == 0 and "DRY RUN" in out and str(fx.game / "d3d9.dll") in out and entry["sha256"] in out,
           "a dry-run use prints the planned copy: " + why(code, out, err))
    for argv in (["conf", "C"], ["native"], ["conf", "none"]):
      code, out, err = fx.run(argv, dry_run=True)
      expect(code == 0 and "DRY RUN" in out, "a dry-run %s prints the plan: %s" % (argv, why(code, out, err)))
    code, out, err = fx.run(fx.adopt_argv("third", fx.dll["c"]), dry_run=True)
    expect(code == 0 and "DRY RUN" in out, "a dry-run adopt prints the plan: " + why(code, out, err))
    code, out, err = fx.run(["use", "second-build", "--dry-run"])
    expect(code == 0 and "DRY RUN" in out, "--dry-run is also accepted after the subcommand: " + why(code, out, err))
    # A running game is the one guard that closing the game fixes, so a preview still shows the plan.
    fx.processes = {"swtor.exe"}
    for argv in (["use", "second-build"], ["conf", "C"], ["native"], ["conf", "none"]):
      code, out, err = fx.run(argv, dry_run=True)
      expect(code == 0 and "DRY RUN" in out and "would be refused right now" in out and "still running" in out,
             "a dry-run %s still previews while the game runs: %s" % (argv, why(code, out, err)))
    expect(fx.snapshot() == before, "the game folder is unchanged")
    expect(log.read_bytes() == log_before and manifest_path.read_bytes() == manifest_before, "log and manifest are unchanged")
    expect("third" not in fx.manifest()["dlls"] and not (fx.data / "builds" / "third").exists(), "nothing was adopted")


def t_status_reports_state():
  with Fixture() as fx:
    code, out, err = fx.run(["status"])
    expect(code == 0 and str(fx.game) in out and "absent (native)" in out and "MISSING" in out,
           "status works before init: " + why(code, out, err))
    fx.ready()
    code, out, err = fx.run(["status"])
    expect(code == 0 and "absent (native)" in out and "dxvk.conf  : absent" in out, "an empty folder reads as native: " + out)
    fx.run(["use", "official-3.2.1"])
    fx.run(["conf", "C"])
    code, out, err = fx.run(["status"])
    sha = fx.manifest()["dlls"]["official-3.2.1"]["sha256"]
    expect("official-3.2.1 (managed)" in out and sha in out, "status names the managed DLL and its hash: " + out)
    expect("DXVK: 3.2.1" in out and "Build: x86_64 gcc 16.2.0" in out, "status prints the log lines to expect: " + out)
    expect("C (managed)" in out and "d3d9.forceSampleRateShading = True" in out, "status names the conf and its lines: " + out)
    (fx.game / "d3d9.dll").write_bytes(b"other")
    (fx.game / "dxvk.conf").write_bytes(b"d3d9.samplerAnisotropy = 2\n")
    code, out, err = fx.run(["status"])
    expect(out.count("UNMANAGED") >= 2, "status flags an unmanaged DLL and conf: " + out)
    fx.processes = {"swtor.exe"}
    code, out, err = fx.run(["status"])
    expect("swtor.exe RUNNING" in out and "launcher.exe not running" in out, "status reports the process state: " + out)


def t_swap_log_has_one_line_per_action():
  with Fixture() as fx:
    fx.ready()
    log = fx.data / "builds" / "swap-log.txt"

    def lines():
      return log.read_text(encoding="utf-8").splitlines()

    expect(len(lines()) == 3, "init and two adopts are logged: %r" % lines())
    fx.run(["use", "official-3.2.1"])
    expect(len(lines()) == 4, "a use adds one line")
    fx.run(["use", "second-build"], dry_run=True)
    expect(len(lines()) == 4, "a dry run adds none")
    fx.processes = {"swtor.exe"}
    fx.run(["native"])
    expect(len(lines()) == 5 and "refused" in lines()[-1], "a refusal is logged too: %r" % lines()[-1])
    stamp = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
    for line in lines():
      fields = line.split("\t")
      expect(len(fields) == 5 and stamp.match(fields[0]), "five tab-separated fields starting with a UTC time: %r" % line)
    fields = lines()[3].split("\t")
    expect(fields[1:] == ["use", "official-3.2.1", fx.manifest()["dlls"]["official-3.2.1"]["sha256"], "ok"],
           "the use line carries action, name, sha256 and result: %r" % fields)


def t_env_overrides_and_flags():
  with Fixture() as fx:
    fx.ready()
    other = fx.root / "elsewhere"
    saved = dict((key, os.environ.get(key)) for key in (ENV_DATA_ROOT, ENV_GAME_DIR))
    os.environ[ENV_DATA_ROOT] = str(fx.data)
    os.environ[ENV_GAME_DIR] = str(fx.game)
    try:
      code, out, err = fx.run(["status"], flags=False)
      expect(code == 0 and str(fx.game) in out and "official-3.2.1" not in out.split("d3d9.dll")[0],
             "the environment variables pick the folders: " + why(code, out, err))
      code, out, err = fx.run(["--game-dir", str(other), "status"], flags=False)
      expect(code == 0 and str(other) in out and "NOT FOUND" in out, "a flag beats the environment: " + why(code, out, err))
    finally:
      for key, value in saved.items():
        if value is None:
          os.environ.pop(key, None)
        else:
          os.environ[key] = value


def t_repo_conf_templates_have_the_d02_lines():
  conf_dir = Path(__file__).resolve().parent / "conf"
  expected = {
    "B": ["d3d9.samplerAnisotropy = 16"],
    "C": ["d3d9.samplerAnisotropy = 16", "d3d9.forceSampleRateShading = True"],
    "R": ["d3d9.samplerAnisotropy = 16", "dxvk.enableDescriptorHeap = False", "dxvk.enableDescriptorBuffer = False"],
  }
  for name, lines in sorted(expected.items()):
    raw = (conf_dir / (name + ".conf")).read_bytes()
    expect(not raw.startswith(BOM), "%s.conf has no byte order mark" % name)
    expect(raw.endswith(b"\n"), "%s.conf ends with a newline" % name)
    text = raw.decode("utf-8")
    expect(text.lstrip().startswith("#"), "%s.conf starts with a comment naming the configuration" % name)
    expect(settings_lines(text) == lines, "%s.conf holds exactly the D-02 settings: %r" % (name, settings_lines(text)))


def t_real_process_lister_reports_this_python():
  if os.name != "nt":
    return  # tasklist exists only on Windows, which is the only place the lister is used
  images = list_running_images()
  me = os.path.basename(sys.executable).lower()
  expect(me in images, "tasklist lists this interpreter (%s); it returned %d image names" % (me, len(images)))


def cmd_selftest():
  tests = sorted((name, func) for name, func in globals().items() if name.startswith("t_") and callable(func))
  failures = []
  for name, func in tests:
    try:
      func()
      print("ok    %s" % name[2:])
    except Exception as err:  # a failed check and an unexpected error both fail the selftest
      failures.append(name)
      print("FAIL  %s: %s: %s" % (name[2:], err.__class__.__name__, err))
  if failures:
    print("SELFTEST FAIL (%d of %d checks failed)" % (len(failures), len(tests)))
    return 1
  print("%d checks passed" % len(tests))
  print("SELFTEST PASS")
  return 0


def harden_output():
  # A path with an unusual character must not turn a status report into a traceback.
  for stream in (sys.stdout, sys.stderr):
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure:
      reconfigure(errors="replace")


if __name__ == "__main__":
  harden_output()
  sys.exit(main())
