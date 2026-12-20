#!/usr/bin/env python3
"""BASE-02 environment record for a capture set.

Plan 01-02 of the SWTOR DXVK fork. Reads the session folders written by
ingest_capture.py (log, client_settings.ini, session.json) plus a one-time
machine query, and writes <prefix>.md and <prefix>.json:

  python -I tools/swtor/env_record.py --set baseline --sessions "*_base01-*" --out <prefix>
  python -I tools/swtor/env_record.py --check-capframex
  python -I tools/swtor/env_record.py selftest

Everything written into the repo has the value of %USERPROFILE% replaced by
the literal %USERPROFILE% (T-01-06). launcher.settings is never read.
Standard library only and standalone. Exit codes: 0 success, 1 selftest
failure, 2 refusal or bad input.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import shutil

try:
  import winreg
except ImportError:  # not Windows
  winreg = None

DEFAULT_DATA_ROOT = r"D:\dxvk-swtor-data"
INI_KEYS = ("AntiAliasingLevel", "MinFrameTime", "FullScreen", "D3DFullScreen", "ShadowMapResolution",
            "ShadowMapNumCascades")
GENERATIONS = {"8.9": "Ada", "8.6": "Ampere", "8.0": "Ampere", "7.5": "Turing", "9.0": "Hopper"}
CFX_KEYS = re.compile(r"Capture|Overlay|Hotkey|Directory|Folder|DisplayChange|Rounding", re.I)


class Refusal(Exception):
  pass


def redact(text):
  up = os.environ.get("USERPROFILE")
  if up:
    text = text.replace(up, "%USERPROFILE%").replace(up.replace("\\", "/"), "%USERPROFILE%")
  return text


def sha256_file(path):
  h = hashlib.sha256()
  with open(path, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
      h.update(chunk)
  return h.hexdigest()


def read_text(path):
  with open(path, "rb") as f:
    data = f.read()
  if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
    return data.decode("utf-16", errors="replace")
  return data.decode("utf-8-sig", errors="replace")


# ---------------------------------------------------------------- parsing

def generation(cc):
  if cc in GENERATIONS:
    return GENERATIONS[cc]
  if cc.startswith("12."):
    return "Blackwell"
  return "unknown generation"


def parse_log(text):
  """Fields of the DXVK log (Pattern 2). Block lines are indented below their header."""
  lines = text.splitlines()
  out = {"dxvk": None, "build": None, "game": None, "binding_model": None, "windowed": None,
         "cache_line": None, "found_config": False, "effective_config": [], "swapchain": [],
         "vs_const_errors": 0, "err_lines": 0}
  idx = re.compile(r"^(?:info|warn|err|debug|trace):")

  def body(line):
    m = idx.match(line)
    return line[m.end():] if m else line

  for i, line in enumerate(lines):
    raw = body(line)
    t = raw.strip()
    if line.startswith("err:"):
      out["err_lines"] += 1
    if "Invalid VS float constant index" in t:
      out["vs_const_errors"] += 1
    if out["dxvk"] is None and t.startswith("DXVK:"):
      out["dxvk"] = t[5:].strip()
    elif out["build"] is None and t.startswith("Build:"):
      out["build"] = t[6:].strip()
    elif out["game"] is None and t.startswith("Game:"):
      out["game"] = t[5:].strip()
    elif out["binding_model"] is None and t.startswith("Binding model:"):
      out["binding_model"] = t[14:].strip()
    elif t.startswith("Windowed:") and out["windowed"] is None:
      out["windowed"] = t[9:].strip()
    elif out["cache_line"] is None and (t.startswith("Cache:") or t.startswith("Created cache file")):
      out["cache_line"] = t
    elif t.startswith("Found config file"):
      out["found_config"] = True
    elif t.startswith("Effective configuration") and not out["effective_config"]:
      for nxt in lines[i + 1:i + 60]:
        b = body(nxt)
        if " = " in b and b.startswith("   "):
          out["effective_config"].append(b.strip())
        else:
          break
    elif t.startswith("Presenter: Actual swapchain properties") and not out["swapchain"]:
      for nxt in lines[i + 1:i + 12]:
        b = body(nxt)
        if b.startswith("   ") and b.strip():
          out["swapchain"].append(b.strip())
        else:
          break
  return out


def parse_ini(text):
  vals = {}
  for line in text.splitlines():
    if "=" in line and not line.lstrip().startswith((";", "#", "[")):
      k, v = line.split("=", 1)
      vals[k.strip()] = v.strip()
  return vals


def limiter_flag(vals):
  raw = vals.get("MinFrameTime")
  if raw is None:
    return "MinFrameTime not present"
  try:
    v = float(raw)
  except ValueError:
    return "MinFrameTime unreadable (%s)" % raw
  if v > 0:
    return "LIMITER ACTIVE (%d fps cap)" % round(1.0 / v)
  return "no limiter"


# ---------------------------------------------------------------- machine

def run(cmd):
  try:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    return r.stdout.strip() if r.returncode == 0 else None
  except (OSError, subprocess.SubprocessError):
    return None


def reg_values(hive, path, view=0):
  if winreg is None:
    return None
  try:
    with winreg.OpenKey(hive, path, 0, winreg.KEY_READ | view) as k:
      out, i = [], 0
      while True:
        try:
          out.append(winreg.EnumValue(k, i)[:2])
          i += 1
        except OSError:
          break
      return out
  except OSError:
    return None


def machine_info():
  info = {"gpu": None, "driver": None, "compute_cap": None, "generation": None,
          "windows": platform.platform(), "layers": [], "gpu_preferences": None, "persistent_env": []}
  q = run(["nvidia-smi", "--query-gpu=name,driver_version,compute_cap", "--format=csv,noheader"])
  if q:
    parts = [p.strip() for p in q.splitlines()[0].split(",")]
    if len(parts) >= 3:
      info["gpu"], info["driver"], info["compute_cap"] = parts[:3]
      info["generation"] = generation(parts[2])
  if winreg is not None:
    for hname, hive in (("HKLM", winreg.HKEY_LOCAL_MACHINE), ("HKCU", winreg.HKEY_CURRENT_USER)):
      for view, vname in ((0, ""), (winreg.KEY_WOW64_32KEY, " (32-bit view)")):
        vals = reg_values(hive, r"SOFTWARE\Khronos\Vulkan\ImplicitLayers", view)
        for name, data in vals or []:
          info["layers"].append({"hive": hname + vname, "manifest": name,
                                 "enabled": (data == 0)})
    g = reg_values(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\DirectX\UserGpuPreferences")
    if g is not None:
      info["gpu_preferences"] = [(n, d) for n, d in g if n == "DirectXUserGlobalSettings" or "swtor" in n.lower()]
    for hive, path in ((winreg.HKEY_CURRENT_USER, "Environment"),
                       (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
      for n, d in reg_values(hive, path) or []:
        if n.upper().startswith(("DXVK_", "VK_", "ENABLE_", "DISABLE_")):
          info["persistent_env"].append("%s=%s" % (n, d))
  return info


def find_capframex_settings():
  cands = [os.path.expandvars(r"%APPDATA%\CapFrameX\Configuration\AppSettings.json"),
           os.path.expandvars(r"%LOCALAPPDATA%\CapFrameX\Configuration\AppSettings.json"),
           os.path.join(os.path.expanduser("~"), "Documents", "CapFrameX", "Configuration", "AppSettings.json")]
  for c in cands:
    if os.path.isfile(c):
      return c
  return None


def flatten(obj, prefix=""):
  if isinstance(obj, dict):
    for k, v in obj.items():
      yield from flatten(v, "%s%s." % (prefix, k))
  elif isinstance(obj, list):
    yield prefix.rstrip("."), json.dumps(obj)[:200]
  else:
    yield prefix.rstrip("."), obj


def cmd_check_capframex():
  p = find_capframex_settings()
  if not p:
    print("REFUSED: AppSettings.json not found under %APPDATA%, %LOCALAPPDATA% or Documents")
    return 2
  print(redact(p))
  try:
    with open(p, encoding="utf-8-sig") as f:
      data = json.load(f)
  except (OSError, ValueError) as e:
    print("REFUSED: cannot parse %s: %s" % (redact(p), e))
    return 2
  for k, v in flatten(data):
    if CFX_KEYS.search(k.split(".")[-1]):
      print(redact("  %s = %s" % (k, v)))
  return 0


# ---------------------------------------------------------------- record

def capture_info(evidence, set_name, explicit):
  path = explicit
  if not path:
    cdir = os.path.join(evidence, "captures")
    if os.path.isdir(cdir):
      for n in sorted(os.listdir(cdir)):
        if n.endswith(".meta.json"):
          try:
            with open(os.path.join(cdir, n), encoding="utf-8") as f:
              m = json.load(f)
          except (OSError, ValueError):
            continue
          if m.get("set") == set_name and os.path.isfile(os.path.join(cdir, str(m.get("file")))):
            path = os.path.join(cdir, m["file"])
            break
  if not path or not os.path.isfile(path):
    return None, {}
  try:
    with open(path, encoding="utf-8-sig") as f:
      info = json.load(f).get("Info", {})
  except (OSError, ValueError, AttributeError):
    return path, {}
  return path, {k: v for k, v in info.items() if isinstance(v, (str, int, float, bool))}


def session_row(sdir):
  row = {"folder": os.path.basename(sdir)}
  try:
    with open(os.path.join(sdir, "session.json"), encoding="utf-8") as f:
      s = json.load(f)
  except (OSError, ValueError):
    s = {}
  row["cfg"] = s.get("cfg", "?")
  row["d3d9_dll"] = s.get("d3d9_dll")
  row["d3d9_dll_sha256"] = s.get("d3d9_dll_sha256")
  row["dxvk_conf"] = s.get("dxvk_conf")
  row["captures"] = s.get("captures", [])
  logp = os.path.join(sdir, "swtor_d3d9.log")
  if row["cfg"] == "A" or (not os.path.isfile(logp) and s.get("dxvk_log", "").startswith("native")):
    row["log"] = None
    row["log_text"] = "native D3D9, no DXVK log"
  elif os.path.isfile(logp):
    row["log"] = parse_log(read_text(logp))
  else:
    row["log"] = None
    row["log_text"] = "LOG MISSING"
  inip = os.path.join(sdir, "client_settings.ini")
  if os.path.isfile(inip):
    vals = parse_ini(read_text(inip))
    row["ini"] = {k: vals.get(k) for k in INI_KEYS}
    row["ini"].update({k: v for k, v in vals.items() if re.search(r"resolution|width|height", k, re.I)})
    row["limiter"] = limiter_flag(vals)
  else:
    row["ini"] = {}
    row["limiter"] = "INI MISSING"
  return row


def build_record(args, machine):
  evidence = args.evidence or os.path.join(args.data_root, "evidence", "phase01")
  sdir = os.path.join(evidence, "sessions")
  if not os.path.isdir(sdir):
    raise Refusal("no sessions folder: %s" % sdir)
  pats = [p for p in args.sessions.split(",") if p]
  names = sorted({n for n in os.listdir(sdir) for p in pats if fnmatch.fnmatch(n, p)})
  if not names:
    raise Refusal("no session folder matches %s" % args.sessions)
  rows = [session_row(os.path.join(sdir, n)) for n in names]
  nip = args.nip
  if not nip:
    nd = os.path.join(evidence, "nip")
    nips = [os.path.join(nd, n) for n in os.listdir(nd) if n.lower().endswith(".nip")] if os.path.isdir(nd) else []
    nip = max(nips, key=os.path.getmtime) if nips else None
  nipinfo = {"path": nip, "sha256": sha256_file(nip)} if nip and os.path.isfile(nip) else {"path": "MISSING", "sha256": None}
  cpath, cinfo = capture_info(evidence, args.set, args.capture_json)
  return {"set": args.set, "machine": machine, "gsync": args.gsync or "NOT RECORDED", "nip": nipinfo,
          "capframex_info": cinfo, "capframex_file": os.path.basename(cpath) if cpath else None,
          "sessions": rows}


def checks(rec):
  out = []
  drivers = set()
  if rec["machine"].get("driver"):
    drivers.add(rec["machine"]["driver"])
  cfx = rec["capframex_info"].get("GPUDriverVersion")
  if cfx:
    drivers.add(str(cfx))
  out.append("Driver: %s" % (", ".join(sorted(drivers)) if drivers else "NOT RECORDED"))
  bm = {r["log"]["binding_model"] for r in rec["sessions"] if r.get("log")}
  out.append("Binding model identical across DXVK sessions: %s (%s)" % (
      "yes" if len(bm) <= 1 else "NO", ", ".join(sorted(str(b) for b in bm)) or "no DXVK sessions"))
  lim = [r["folder"] for r in rec["sessions"] if r["limiter"].startswith("LIMITER")]
  out.append("In-game limiter (D-10): %s" % ("ACTIVE in " + ", ".join(lim) if lim else "none active"))
  env = rec["machine"].get("persistent_env", [])
  for lay in rec["machine"].get("layers", []):
    if lay.get("enabled"):
      has = any(e.upper().startswith("DISABLE_") for e in env)
      out.append("Implicit layer enabled: %s (%s); %s" % (
          os.path.basename(lay["manifest"]), lay["hive"],
          "persistent DISABLE_ variable present" if has else "set its DISABLE_ variable at launch (launch-measure.cmd) and note it"))
  vs = ", ".join("%s=%d" % (r["folder"], r["log"]["vs_const_errors"]) for r in rec["sessions"] if r.get("log"))
  out.append("VS-constant errors per session: " + (vs or "n/a"))
  return out


def render_md(rec):
  m = rec["machine"]
  md = ["# Environment record: set `%s`\n" % rec["set"], "## Machine\n"]
  md.append("- GPU: %s, driver %s, compute capability %s (%s)" % (
      m.get("gpu"), m.get("driver"), m.get("compute_cap"), m.get("generation")))
  md.append("- Windows: %s" % m.get("windows"))
  md.append("- G-Sync / VRR: %s" % rec["gsync"])
  md.append("- Profile Inspector backup: %s (sha256 %s)" % (rec["nip"]["path"], rec["nip"]["sha256"]))
  md.append("- GPU preference registry: %s" % (m.get("gpu_preferences") or "none"))
  md.append("- Persistent environment variables: %s" % (", ".join(m.get("persistent_env", [])) or "none"))
  md.append("- Implicit Vulkan layers:")
  for lay in m.get("layers", []) or []:
    md.append("  - %s [%s] %s" % (lay["manifest"], lay["hive"], "enabled" if lay["enabled"] else "disabled"))
  if not m.get("layers"):
    md.append("  - none listed")
  md.append("- CapFrameX capture info (%s):" % rec["capframex_file"])
  for k, v in rec["capframex_info"].items():
    md.append("  - %s: %s" % (k, v))
  md.append("\n## Sessions\n")
  for r in rec["sessions"]:
    md.append("### %s (cfg %s)\n" % (r["folder"], r["cfg"]))
    md.append("- d3d9.dll: %s (sha256 %s), dxvk.conf: %s" % (r["d3d9_dll"], r["d3d9_dll_sha256"], r["dxvk_conf"]))
    if r.get("log"):
      L = r["log"]
      md.append("- DXVK: %s | Build: %s | Game: %s" % (L["dxvk"], L["build"], L["game"]))
      md.append("- Binding model: %s" % L["binding_model"])
      md.append("- Config file found: %s" % ("yes" if L["found_config"] else "no"))
      md.append("- Effective configuration: %s" % ("; ".join(L["effective_config"]) or "none logged"))
      md.append("- Swapchain (present mode, extent, image count, refresh): %s" % ("; ".join(L["swapchain"]) or "not logged"))
      md.append("- Windowed: %s" % L["windowed"])
      md.append("- Shader cache: %s" % L["cache_line"])
      md.append("- VS-constant errors: %d, total err lines: %d" % (L["vs_const_errors"], L["err_lines"]))
    else:
      md.append("- %s" % r.get("log_text"))
    md.append("- client_settings.ini: %s" % ", ".join("%s=%s" % kv for kv in r["ini"].items()))
    md.append("- Frame limiter: %s\n" % r["limiter"])
  md.append("## Checks\n")
  for c in checks(rec):
    md.append("- " + c)
  md.append("")
  return "\n".join(md)


def cmd_record(args):
  machine = machine_info()
  rec = build_record(args, machine)
  md = redact(render_md(rec))
  js = redact(json.dumps(rec, indent=2, default=str))
  os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
  with open(args.out + ".md", "w", encoding="utf-8", newline="\n") as f:
    f.write(md)
  with open(args.out + ".json", "w", encoding="utf-8", newline="\n") as f:
    f.write(js)
  print("wrote %s.md and %s.json (%d session(s))" % (args.out, args.out, len(rec["sessions"])))
  for c in checks(rec):
    print("  " + redact(c))
  return 0


# ---------------------------------------------------------------- selftest

def selftest():
  fails = []

  def check(name, cond):
    if not cond:
      fails.append(name)

  tmp = tempfile.mkdtemp(prefix="envself_")
  try:
    ev = os.path.join(tmp, "ev")
    s = os.path.join(ev, "sessions")
    d1 = os.path.join(s, "20260101_base01-aa-1_B")
    d2 = os.path.join(s, "20260101_base01-aa-2_A")
    d3 = os.path.join(s, "20260101_other_B")
    for d in (d1, d2, d3):
      os.makedirs(d)
    with open(os.path.join(d1, "swtor_d3d9.log"), "w") as f:
      f.write("info:  Game: swtor.exe\ninfo:  DXVK: 3.2.1\ninfo:  Build: x86_64 gcc 16.2.0\n"
              "info:  Found config file: dxvk.conf\ninfo:  Effective configuration:\n"
              "info:    d3d9.samplerAnisotropy = 16\ninfo:  Binding model: Descriptor heap\n"
              "info:  Presenter: Actual swapchain properties:\ninfo:    Present mode: FIFO\n"
              "info:    Buffer size:  3440x1440\ninfo:    Image count:  3\ninfo:  Windowed: true\n"
              "info:  Cache: 100 shaders\n"
              "err:   CreateShaderModule: Invalid VS float constant index 305\n"
              "err:   CreateShaderModule: Invalid VS float constant index 305\n")
    with open(os.path.join(d1, "client_settings.ini"), "w") as f:
      f.write("[Settings]\nMinFrameTime = 4.9999999e-003\nAntiAliasingLevel = 0\n")
    with open(os.path.join(d2, "client_settings.ini"), "w") as f:
      f.write("[Settings]\nMinFrameTime = 0\n")
    with open(os.path.join(d1, "session.json"), "w") as f:
      json.dump({"cfg": "B", "d3d9_dll": "official-3.2.1", "d3d9_dll_sha256": "ab" * 32, "dxvk_conf": "B"}, f)
    with open(os.path.join(d2, "session.json"), "w") as f:
      json.dump({"cfg": "A", "dxvk_log": "native, none expected"}, f)
    args = argparse.Namespace(data_root=tmp, evidence=ev, set="baseline", sessions="*_base01-aa-*",
                              out=None, gsync=None, nip=None, capture_json=None)
    rec = build_record(args, {"driver": "621.47", "layers": [], "persistent_env": []})
    check("two sessions matched", [r["folder"] for r in rec["sessions"]] ==
          ["20260101_base01-aa-1_B", "20260101_base01-aa-2_A"])
    b, a = rec["sessions"]
    check("dxvk", b["log"]["dxvk"] == "3.2.1")
    check("build", b["log"]["build"] == "x86_64 gcc 16.2.0")
    check("binding", b["log"]["binding_model"] == "Descriptor heap")
    check("vs errors", b["log"]["vs_const_errors"] == 2)
    check("effective config", b["log"]["effective_config"] == ["d3d9.samplerAnisotropy = 16"])
    check("swapchain", any("FIFO" in x for x in b["log"]["swapchain"]))
    check("windowed", b["log"]["windowed"] == "true")
    check("limiter flagged", b["limiter"] == "LIMITER ACTIVE (200 fps cap)")
    check("no limiter", a["limiter"] == "no limiter")
    check("native text", a["log_text"] == "native D3D9, no DXVK log")
    md = render_md(rec)
    check("md native", "native D3D9, no DXVK log" in md)
    check("md limiter", "LIMITER ACTIVE (200 fps cap)" in md)
    check("md nip missing", "MISSING" in md)
    check("md gsync", "NOT RECORDED" in md)
    up = os.environ.get("USERPROFILE")
    if up:
      check("redaction", redact("x " + up + "\\y") == "x %USERPROFILE%\\y")
    check("generation", generation("8.9") == "Ada" and generation("12.0") == "Blackwell")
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
  ap = argparse.ArgumentParser(description="BASE-02 environment record")
  ap.add_argument("command", nargs="?", choices=["selftest"])
  ap.add_argument("--data-root", default=os.environ.get("SWTOR_DATA_ROOT", DEFAULT_DATA_ROOT))
  ap.add_argument("--evidence", default=None)
  ap.add_argument("--game-dir", default=os.environ.get(
      "SWTOR_RETAILCLIENT", r"D:\Star Wars - The Old Republic\swtor\retailclient"))
  ap.add_argument("--repo-evidence", default=None)
  ap.add_argument("--set")
  ap.add_argument("--sessions", help="comma-separated folder names or fnmatch patterns")
  ap.add_argument("--out")
  ap.add_argument("--gsync")
  ap.add_argument("--nip")
  ap.add_argument("--capture-json")
  ap.add_argument("--check-capframex", action="store_true")
  args = ap.parse_args(argv)
  try:
    if args.command == "selftest":
      return selftest()
    if args.check_capframex:
      return cmd_check_capframex()
    if not (args.set and args.sessions and args.out):
      raise Refusal("need --set, --sessions and --out")
    return cmd_record(args)
  except Refusal as e:
    print("REFUSED: %s" % e)
    return 2


if __name__ == "__main__":
  sys.exit(main())
