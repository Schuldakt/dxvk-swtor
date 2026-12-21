#!/usr/bin/env python3
"""Ingest one SWTOR launch: rename its CapFrameX captures, keep its log and INI.

Plan 01-02 of the SWTOR DXVK fork. After each launch the author runs

  python -I tools/swtor/ingest_capture.py session --id s01 --cfg B --set baseline --round 1 --spots fleet,dummy,foliage

which (all-or-nothing, nothing moves until everything checks out):
  - moves the oldest N captures from <evidence>/captures/inbox/ to
    <cfg>_<spot>_r<NN>__<original>.json with a .meta.json sidecar (D-14);
  - copies swtor_d3d9.log and client_settings.ini into
    <evidence>/sessions/<YYYYMMDD>_<id>_<cfg>/ before the next launch truncates
    them (Pitfall 7), plus the INI into the repo evidence folder (D-13).

Standard library only and standalone:  python -I tools/swtor/ingest_capture.py <command>
Exit codes: 0 success, 1 selftest failure, 2 refusal or bad input.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

DEFAULT_DATA_ROOT = r"D:\dxvk-swtor-data"
DEFAULT_GAME_DIR = r"D:\Star Wars - The Old Republic\swtor\retailclient"
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_REPO_EVIDENCE = os.path.join(REPO, ".planning", "phases", "01-baseline-and-stock-build", "evidence")
CFGS = ("A", "B", "C", "Bs", "R")
EXPECTED_CONFS = {"B": ("B",), "Bs": ("B",), "C": ("C",), "R": ("R", "B")}
MIN_DURATION = 59.5


class Refusal(Exception):
  pass


def sha256_file(path):
  h = hashlib.sha256()
  with open(path, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
      h.update(chunk)
  return h.hexdigest()


def redact_bytes(data):
  up = os.environ.get("USERPROFILE")
  if up:
    for variant in (up, up.replace("\\", "/")):
      data = data.replace(variant.encode("utf-8"), b"%USERPROFILE%")
  return data


def load_manifest(data_root):
  path = os.path.join(data_root, "builds", "manifest.json")
  try:
    with open(path, encoding="utf-8") as f:
      return json.load(f)
  except (OSError, ValueError) as e:
    raise Refusal("cannot read manifest %s: %s" % (path, e))


def parse_log(path):
  """Fields of the DXVK log that go into the sidecar (Pattern 2)."""
  out = {"dxvk": None, "build": None, "binding_model": None, "cache_line": None, "vs_const_errors": 0}
  try:
    with open(path, encoding="utf-8", errors="replace") as f:
      lines = f.read().splitlines()
  except OSError:
    return out
  for line in lines:
    text = re.sub(r"^(?:info|warn|err|debug|trace):\s*", "", line).strip()
    if "Invalid VS float constant index" in text:
      out["vs_const_errors"] += 1
    if out["dxvk"] is None and text.startswith("DXVK:"):
      out["dxvk"] = text[5:].strip()
    elif out["build"] is None and text.startswith("Build:"):
      out["build"] = text[6:].strip()
    elif out["binding_model"] is None and text.startswith("Binding model:"):
      out["binding_model"] = text[14:].strip()
    elif out["cache_line"] is None and (text.startswith("Cache:") or text.startswith("Created cache file")):
      out["cache_line"] = text
  return out


def check_game_state(cfg, game_dir, manifest):
  """Returns (dll_name, dll_sha, conf_name) of the active setup, or refuses."""
  dll = os.path.join(game_dir, "d3d9.dll")
  if cfg == "A":
    if os.path.exists(dll):
      raise Refusal("cfg A is native D3D9 but %s exists; run swap_dll.py native first" % dll)
    return None, None, None
  if not os.path.isfile(dll):
    raise Refusal("cfg %s needs a DXVK d3d9.dll in %s but none is there" % (cfg, game_dir))
  sha = sha256_file(dll)
  names = [n for n, d in manifest.get("dlls", {}).items() if d.get("sha256") == sha]
  if not names:
    raise Refusal("d3d9.dll in the game folder (sha256 %s) is not in the manifest" % sha[:16])
  conf = os.path.join(game_dir, "dxvk.conf")
  if not os.path.isfile(conf):
    raise Refusal("cfg %s needs dxvk.conf in %s but none is there" % (cfg, game_dir))
  csha = sha256_file(conf)
  cname = next((n for n, c in manifest.get("confs", {}).items() if c.get("sha256") == csha), None)
  if cname is None or cname not in EXPECTED_CONFS[cfg]:
    raise Refusal("dxvk.conf matches conf %s but cfg %s needs conf %s" % (
        cname or "(none in manifest)", cfg, "/".join(EXPECTED_CONFS[cfg])))
  return names[0], sha, cname


def cmd_session(args):
  cfg = args.cfg
  if cfg not in CFGS:
    raise Refusal("unknown cfg %s (use %s)" % (cfg, ", ".join(CFGS)))
  if not re.match(r"^[A-Za-z0-9_.-]+$", args.id):
    raise Refusal("session id may only contain letters, digits, _ . -")
  spots = [s for s in (args.spots or "").split(",") if s]
  for s in spots:
    if not re.match(r"^[a-z0-9]+$", s):
      raise Refusal("bad spot name %s" % s)
  evidence = args.evidence or os.path.join(args.data_root, "evidence", "phase01")
  repo_ev = args.repo_evidence or DEFAULT_REPO_EVIDENCE
  inbox = os.path.join(evidence, "captures", "inbox")
  cdir = os.path.join(evidence, "captures")
  ini_path = args.settings_ini or os.path.expandvars(r"%LOCALAPPDATA%\SWTOR\swtor\settings\client_settings.ini")
  log_path = os.path.join(args.game_dir, "swtor_d3d9.log")
  today = datetime.date.today().strftime("%Y%m%d")
  sess_dir = os.path.join(evidence, "sessions", "%s_%s_%s" % (today, args.id, cfg))

  # ---- validation phase: nothing moves until all of this passes
  manifest = load_manifest(args.data_root) if cfg != "A" else {}
  dll_name, dll_sha, conf_name = check_game_state(cfg, args.game_dir, manifest)
  if not os.path.isfile(ini_path):
    raise Refusal("settings INI not found: %s" % ini_path)
  if os.path.exists(sess_dir):
    raise Refusal("session folder already exists: %s" % sess_dir)

  picked = []
  if spots:
    inbox_files = []
    if os.path.isdir(inbox):
      inbox_files = sorted((os.path.join(inbox, n) for n in os.listdir(inbox) if n.lower().endswith(".json")),
                           key=lambda p: (os.path.getmtime(p), p))
    if len(inbox_files) < len(spots):
      listing = ", ".join(os.path.basename(p) for p in inbox_files) or "(empty)"
      raise Refusal("%d spots but %d files in inbox: %s" % (len(spots), len(inbox_files), listing))
    picked = inbox_files[:len(spots)]
    for p in picked:
      try:
        with open(p, encoding="utf-8-sig") as f:
          d = json.load(f)
        proc = d["Info"]["ProcessName"]
      except (OSError, ValueError, KeyError, TypeError) as e:
        raise Refusal("%s: cannot read Info.ProcessName (%s)" % (os.path.basename(p), e))
      if str(proc).lower() not in ("swtor.exe", "swtor"):
        raise Refusal("%s: ProcessName is %r, expected swtor.exe" % (os.path.basename(p), proc))

  log_info = {"dxvk": None, "build": None, "binding_model": None, "cache_line": None, "vs_const_errors": 0}
  log_mtime = None
  if cfg != "A":
    if not os.path.isfile(log_path):
      raise Refusal("DXVK log not found: %s" % log_path)
    log_mtime = os.path.getmtime(log_path)
    # DXVK writes its log at startup, so a good log is older than its captures.
    # The fixed point is when the active DLL was put in place: a log or a
    # capture from before that belongs to an earlier launch on another DLL.
    dll_mtime = os.path.getmtime(os.path.join(args.game_dir, "d3d9.dll"))
    iso = lambda t: datetime.datetime.fromtimestamp(t).isoformat(timespec="seconds")
    if log_mtime < dll_mtime:
      raise Refusal("stale log: %s is from %s, older than the installed d3d9.dll at %s" % (
          log_path, iso(log_mtime), iso(dll_mtime)))
    if picked:
      earliest = min(os.path.getmtime(p) for p in picked)
      if earliest < dll_mtime:
        raise Refusal("stale capture: earliest capture at %s is older than the installed d3d9.dll at %s" % (
            iso(earliest), iso(dll_mtime)))
    log_info = parse_log(log_path)

  runs = {}
  for spot in spots:
    last = 0
    if os.path.isdir(cdir):
      for n in os.listdir(cdir):
        if n.endswith(".meta.json"):
          try:
            with open(os.path.join(cdir, n), encoding="utf-8") as f:
              m = json.load(f)
          except (OSError, ValueError):
            continue
          if m.get("set") == args.set and m.get("cfg") == cfg and m.get("spot") == spot:
            last = max(last, int(m.get("run") or 0))
    runs[spot] = last + 1

  # ---- commit phase
  now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
  os.makedirs(sess_dir)
  captures_out = []
  summaries = []
  for spot, src in zip(spots, picked):
    orig = os.path.basename(src)
    new = "%s_%s_r%02d__%s" % (cfg, spot, runs[spot], orig)
    dst = os.path.join(cdir, new)
    est = 0.0
    try:
      with open(src, encoding="utf-8-sig") as f:
        d = json.load(f)
      for run in d.get("Runs", []):
        est += sum(x for x in run["CaptureData"]["MsBetweenPresents"] if isinstance(x, (int, float)) and x > 0)
      est /= 1000.0
    except (OSError, ValueError, KeyError, TypeError):
      est = 0.0
    digest = sha256_file(src)
    shutil.move(src, dst)
    meta = {"set": args.set, "cfg": cfg, "spot": spot, "run": runs[spot], "round": args.round,
            "session": args.id, "file": new, "original_name": orig, "sha256": digest,
            "ingested_utc": now, "note": args.note or "", "log": log_info}
    with open(dst[:-5] + ".meta.json", "w", encoding="utf-8", newline="\n") as f:
      json.dump(meta, f, indent=2)
    captures_out.append(new)
    summaries.append((new, est))

  if cfg != "A":
    shutil.copy2(log_path, os.path.join(sess_dir, "swtor_d3d9.log"))
  shutil.copy2(ini_path, os.path.join(sess_dir, "client_settings.ini"))
  repo_ini_dir = os.path.join(repo_ev, "client_settings")
  os.makedirs(repo_ini_dir, exist_ok=True)
  with open(ini_path, "rb") as f:
    data = f.read()
  with open(os.path.join(repo_ini_dir, args.id + ".ini"), "wb") as f:
    f.write(redact_bytes(data))
  session = {"id": args.id, "set": args.set, "cfg": cfg, "round": args.round, "spots": spots,
             "captures": captures_out, "d3d9_dll": dll_name, "d3d9_dll_sha256": dll_sha,
             "dxvk_conf": conf_name, "note": args.note or "", "ingested_utc": now,
             "dxvk_log": ("native, none expected" if cfg == "A" else "swtor_d3d9.log"),
             "log_mtime": (datetime.datetime.fromtimestamp(log_mtime, datetime.timezone.utc).strftime(
                 "%Y-%m-%dT%H:%M:%SZ") if log_mtime else None)}
  with open(os.path.join(sess_dir, "session.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(session, f, indent=2)

  print("session %s (%s): %d capture(s), folder %s" % (args.id, cfg, len(captures_out), sess_dir))
  for name, est in summaries:
    flag = "  WARNING: under %.1f s, repeat this run" % MIN_DURATION if est < MIN_DURATION else ""
    print("  %s  ~%.1f s%s" % (name, est, flag))
  if cfg != "A":
    print("  log: DXVK %s | %s | %s | VS const errors %d" % (
        log_info["dxvk"], log_info["build"], log_info["binding_model"], log_info["vs_const_errors"]))
  return 0


# ---------------------------------------------------------------- selftest

def _cap(path, ms, process="swtor.exe", mtime=None):
  with open(path, "w", encoding="utf-8") as f:
    json.dump({"Info": {"ProcessName": process}, "Runs": [{"CaptureData": {
        "TimeInSeconds": [0.0] * len(ms), "MsBetweenPresents": ms}}]}, f)
  if mtime is not None:
    os.utime(path, (mtime, mtime))


def selftest():
  fails = []

  def check(name, cond):
    if not cond:
      fails.append(name)

  def refuses(name, ns, word=None):
    try:
      cmd_session(ns)
      fails.append(name + ": did not refuse")
    except Refusal as e:
      if word and word not in str(e):
        fails.append("%s: reason %r lacks %r" % (name, str(e), word))

  tmp = tempfile.mkdtemp(prefix="ingself_")
  try:
    dr = os.path.join(tmp, "data")
    gd = os.path.join(tmp, "game")
    re_ = os.path.join(tmp, "repo_ev")
    ini = os.path.join(tmp, "client_settings.ini")
    os.makedirs(os.path.join(dr, "builds"))
    os.makedirs(gd)
    ev = os.path.join(dr, "evidence", "phase01")
    inbox = os.path.join(ev, "captures", "inbox")
    os.makedirs(inbox)
    dll_bytes, confb, confc = b"fakedll", b"d3d9.samplerAnisotropy = 16\n", b"conf C\n"
    sha = lambda b: hashlib.sha256(b).hexdigest()
    with open(os.path.join(dr, "builds", "manifest.json"), "w") as f:
      json.dump({"schema": 1, "dlls": {"official-3.2.1": {"sha256": sha(dll_bytes)}},
                 "confs": {"B": {"sha256": sha(confb)}, "C": {"sha256": sha(confc)}}}, f)
    with open(ini, "w") as f:
      f.write("[Settings]\nMinFrameTime = 0\nPath = %s\n" % os.environ.get("USERPROFILE", "C:\\Users\\nobody"))
    log = os.path.join(gd, "swtor_d3d9.log")
    with open(log, "w") as f:
      f.write("info:  DXVK: 3.2.1\ninfo:  Build: x86_64 gcc 16.2.0\ninfo:  Binding model: Descriptor heap\n"
              "info:  Cache: 120 shaders\nerr:   CreateShaderModule: Invalid VS float constant index 305\n")
    base = dict(data_root=dr, evidence=ev, game_dir=gd, repo_evidence=re_, settings_ini=ini,
                set="baseline", round=1, note="crowd 10", id="s01", cfg="B", spots="fleet,dummy,foliage")
    mk = lambda **kw: argparse.Namespace(**dict(base, **kw))
    import time
    t0 = time.time() - 1000
    ms = [5.0] * 13000  # 65 s

    # game state refusals
    refuses("B without dll", mk(), "none is there")
    with open(os.path.join(gd, "d3d9.dll"), "wb") as f:
      f.write(b"other")
    refuses("B unknown dll", mk(), "not in the manifest")
    with open(os.path.join(gd, "d3d9.dll"), "wb") as f:
      f.write(dll_bytes)
    with open(os.path.join(gd, "dxvk.conf"), "wb") as f:
      f.write(confc)
    refuses("B with conf C", mk(), "needs conf B")
    with open(os.path.join(gd, "dxvk.conf"), "wb") as f:
      f.write(confb)
    refuses("A with dll", mk(cfg="A"), "native")

    # too few files moves nothing
    for i in range(2):
      _cap(os.path.join(inbox, "CapFrameX-swtor.exe-%d.json" % i), ms, mtime=t0 + i)
    refuses("two files three spots", mk(), "3 spots but 2 files")
    check("nothing moved", len(os.listdir(inbox)) == 2)
    check("no session folder", not os.path.isdir(os.path.join(ev, "sessions")))
    _cap(os.path.join(inbox, "CapFrameX-swtor.exe-2.json"), ms, mtime=t0 + 2)
    dll_path = os.path.join(gd, "d3d9.dll")
    os.utime(dll_path, (t0 - 100, t0 - 100))
    os.utime(log, (t0 - 500, t0 - 500))
    refuses("stale log", mk(), "stale log")
    # a startup log older than its captures is the normal case and must pass the check
    os.utime(dll_path, (t0 + 1, t0 + 1))
    os.utime(log, (t0 + 2, t0 + 2))
    refuses("stale capture", mk(), "stale capture")
    os.utime(dll_path, (t0 - 100, t0 - 100))
    os.utime(log, (t0 - 50, t0 - 50))

    # bad process name
    _cap(os.path.join(inbox, "CapFrameX-other.json"), ms, process="notepad.exe", mtime=t0 - 10)
    refuses("wrong process", mk(), "ProcessName")
    os.remove(os.path.join(inbox, "CapFrameX-other.json"))

    # good session
    cmd_session(mk())
    cd = os.path.join(ev, "captures")
    names = sorted(n for n in os.listdir(cd) if n.endswith(".json") and not n.endswith(".meta.json"))
    check("renamed r01", names == ["B_dummy_r01__CapFrameX-swtor.exe-1.json", "B_fleet_r01__CapFrameX-swtor.exe-0.json",
                                    "B_foliage_r01__CapFrameX-swtor.exe-2.json"])
    with open(os.path.join(cd, "B_fleet_r01__CapFrameX-swtor.exe-0.meta.json")) as f:
      m = json.load(f)
    check("sidecar fields", m["set"] == "baseline" and m["cfg"] == "B" and m["spot"] == "fleet" and m["run"] == 1
          and m["round"] == 1 and m["note"] == "crowd 10" and len(m["sha256"]) == 64)
    check("sidecar log", m["log"]["dxvk"] == "3.2.1" and m["log"]["vs_const_errors"] == 1
          and m["log"]["binding_model"] == "Descriptor heap" and m["log"]["cache_line"] == "Cache: 120 shaders")
    sd = [d for d in os.listdir(os.path.join(ev, "sessions"))][0]
    check("session name", sd.endswith("_s01_B"))
    sdir = os.path.join(ev, "sessions", sd)
    check("session files", all(os.path.isfile(os.path.join(sdir, n)) for n in
                               ("swtor_d3d9.log", "client_settings.ini", "session.json")))
    rp = os.path.join(re_, "client_settings", "s01.ini")
    check("repo ini", os.path.isfile(rp))
    up = os.environ.get("USERPROFILE")
    if up and os.path.isfile(rp):
      check("ini redacted", up.encode() not in open(rp, "rb").read())

    # second session -> r02
    for i in range(3):
      _cap(os.path.join(inbox, "CapFrameX-swtor.exe-n%d.json" % i), ms, mtime=t0 + 10 + i)
    cmd_session(mk(id="s02"))
    check("r02", os.path.isfile(os.path.join(cd, "B_fleet_r02__CapFrameX-swtor.exe-n0.json")))

    # native
    os.remove(os.path.join(gd, "d3d9.dll"))
    for i in range(3):
      _cap(os.path.join(inbox, "CapFrameX-swtor.exe-a%d.json" % i), ms, mtime=t0 + 20 + i)
    cmd_session(mk(id="s03", cfg="A"))
    sa = [d for d in os.listdir(os.path.join(ev, "sessions")) if d.endswith("_s03_A")][0]
    check("A no log copy", not os.path.exists(os.path.join(ev, "sessions", sa, "swtor_d3d9.log")))
    with open(os.path.join(ev, "sessions", sa, "session.json")) as f:
      check("A session note", json.load(f)["dxvk_log"] == "native, none expected")

    # premise session: no spots
    with open(os.path.join(gd, "d3d9.dll"), "wb") as f:
      f.write(dll_bytes)
    os.utime(os.path.join(gd, "d3d9.dll"), (t0 - 100, t0 - 100))
    n_before = len(os.listdir(cd))
    cmd_session(mk(id="s04", spots=""))
    sp = [d for d in os.listdir(os.path.join(ev, "sessions")) if d.endswith("_s04_B")][0]
    check("premise files", os.path.isfile(os.path.join(ev, "sessions", sp, "swtor_d3d9.log")))
    check("premise no captures", len(os.listdir(cd)) == n_before)
  except Exception as e:
    fails.append("exception: %r" % (e,))
  finally:
    shutil.rmtree(tmp, ignore_errors=True)
  if fails:
    for f in fails:
      print("FAIL " + f)
    return 1
  print("SELFTEST PASS")
  return 0


def main(argv=None):
  common = argparse.ArgumentParser(add_help=False)
  common.add_argument("--data-root", default=os.environ.get("SWTOR_DATA_ROOT", DEFAULT_DATA_ROOT))
  common.add_argument("--evidence", default=None)
  common.add_argument("--game-dir", default=os.environ.get("SWTOR_RETAILCLIENT", DEFAULT_GAME_DIR))
  common.add_argument("--repo-evidence", default=None)
  ap = argparse.ArgumentParser(description="Ingest one SWTOR launch's captures, log and INI")
  sub = ap.add_subparsers(dest="cmd", required=True)
  p = sub.add_parser("session", parents=[common], help="ingest the captures and evidence of one launch")
  p.add_argument("--id", required=True)
  p.add_argument("--cfg", required=True, choices=CFGS)
  p.add_argument("--set", default="baseline")
  p.add_argument("--round", type=int, default=None)
  p.add_argument("--spots", default="")
  p.add_argument("--note", default="")
  p.add_argument("--settings-ini", default=None)
  sub.add_parser("selftest", parents=[common], help="check the ingest logic on fixtures")
  args = ap.parse_args(argv)
  try:
    if args.cmd == "session":
      return cmd_session(args)
    return selftest()
  except Refusal as e:
    print("REFUSED: %s" % e)
    return 2


if __name__ == "__main__":
  sys.exit(main())
