#!/usr/bin/env python3
"""Turn CapFrameX captures plus ingest sidecars into committed tables.

Plan 01-02 of the SWTOR DXVK fork. One tool and one 1%-low definition for
configurations A, B and C (D-09): average fps = frames * 1000 / sum(ms), and
P1 = the R-8 quantile (tau 0.01) of per-frame fps over MsBetweenPresents,
which is how CapFrameX computes both. Nothing is copied by hand (D-14): the
`report` command writes Markdown, CSV and JSON from the raw files.

Subcommands: metrics, report, compare, selftest.
Standard library only and standalone:  python -I tools/swtor/analyze_captures.py <command>
Exit codes: 0 success, 1 selftest failure, 2 refusal or bad input.
"""
import argparse
import collections
import csv
import decimal
import io
import json
import math
import os
import shutil
import sys
import tempfile

DEFAULT_DATA_ROOT = r"D:\dxvk-swtor-data"
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# two-sided 95% Student t
T95 = {1:12.706, 2:4.303, 3:3.182, 4:2.776, 5:2.571, 6:2.447, 7:2.365,
       8:2.306, 9:2.262, 10:2.228, 12:2.179, 14:2.145, 16:2.120,
       18:2.101, 20:2.086, 24:2.064, 30:2.042}


class Refusal(Exception):
  pass


def redact(text):
  up = os.environ.get("USERPROFILE")
  if up:
    text = text.replace(up, "%USERPROFILE%").replace(up.replace("\\", "/"), "%USERPROFILE%")
  return text


# ---------------------------------------------------------------- formulas

def r8(xs, tau):
  """Quantile definition R-8 (MathNet SortedArrayStatistics.Quantile)."""
  xs = sorted(xs)
  n = len(xs)
  if n == 0:
    return float("nan")
  if tau <= 0 or n == 1:
    return xs[0]
  if tau >= 1:
    return xs[-1]
  h = (n + 1.0 / 3) * tau + 1.0 / 3
  hf = int(h)
  if hf < 1:
    return xs[0]
  if hf >= n:
    return xs[-1]
  return xs[hf - 1] + (h - hf) * (xs[hf] - xs[hf - 1])


def t95(df):
  ks = [k for k in sorted(T95) if k <= df]
  return T95[ks[-1]] if ks else 12.706  # step down: conservative


def mean(v):
  return sum(v) / len(v)


def sd(v):
  if len(v) < 2:
    return float("nan")
  m = mean(v)
  return (sum((x - m) ** 2 for x in v) / (len(v) - 1)) ** 0.5


def pooled(groups):
  """groups: {key: [metric per run]} -> (relative SD, degrees of freedom)."""
  num = den = 0.0
  for vals in groups.values():
    n = len(vals)
    if n < 2:
      continue
    m = mean(vals)
    s2 = sum((x - m) ** 2 for x in vals) / (n - 1)
    num += (n - 1) * s2 / (m * m)
    den += n - 1
  if den == 0:
    return float("nan"), 0
  return (num / den) ** 0.5, int(den)


def band(sp, df, n1, n2):
  return t95(df) * sp * (1.0 / n1 + 1.0 / n2) ** 0.5


def guide_verdict(ratio, bnd, guide):
  """D-15: the guide is a reading aid, not a rule."""
  if bnd != bnd:
    return "inconclusive"
  if ratio + bnd < guide:
    return "below guide"
  if ratio - bnd >= guide:
    return "above guide"
  return "inconclusive"


def r1(x):
  """Round half away from zero to 1 decimal (CapFrameX display)."""
  if x != x:
    return "nan"
  return str(decimal.Decimal(repr(float(x))).quantize(decimal.Decimal("0.1"), rounding=decimal.ROUND_HALF_UP))


def fmt(x, nd=2):
  return "nan" if x != x else ("%.*f" % (nd, x))


# ---------------------------------------------------------------- capture IO

def load_capture(path):
  """Returns a dict with frames, duration_s, avg, p1, p01, process, present_mode or error."""
  try:
    with open(path, encoding="utf-8-sig") as f:
      d = json.load(f)
  except (OSError, ValueError) as e:
    return {"error": "unreadable (%s)" % e}
  if not isinstance(d, dict):
    return {"error": "top level is not an object"}
  runs = d.get("Runs")
  if not isinstance(runs, list) or not runs:
    return {"error": "missing key Runs"}
  t, ms, pm = [], [], []
  for run in runs:
    cd = run.get("CaptureData") if isinstance(run, dict) else None
    if not isinstance(cd, dict):
      return {"error": "missing key CaptureData"}
    if "MsBetweenPresents" not in cd:
      return {"error": "missing key MsBetweenPresents"}
    m = cd["MsBetweenPresents"]
    ti = cd.get("TimeInSeconds") or [0.0] * len(m)
    t += list(ti) if len(ti) == len(m) else [0.0] * len(m)
    ms += list(m)
    pm += list(cd.get("PresentMode") or [])
  v = [x for x in ms if isinstance(x, (int, float)) and x > 0 and math.isfinite(x)]
  if not v:
    return {"error": "no valid MsBetweenPresents values"}
  fps = [1000.0 / x for x in v]
  info = d.get("Info") if isinstance(d.get("Info"), dict) else {}
  dom = collections.Counter(pm).most_common(1)[0][0] if pm else "n/a"
  return {"frames": len(v), "duration_s": sum(v) / 1000.0,
          "avg": len(v) * 1000.0 / sum(v), "p1": r8(fps, 0.01), "p01": r8(fps, 0.001),
          "process": info.get("ProcessName", "n/a"), "present_mode": str(dom)}


def load_set(evidence, set_name, min_duration):
  """Read every sidecar of a set. Returns (runs, excluded)."""
  cdir = os.path.join(evidence, "captures")
  runs, excluded = [], []
  if not os.path.isdir(cdir):
    raise Refusal("no captures folder: %s" % cdir)
  for name in sorted(os.listdir(cdir)):
    if not name.endswith(".meta.json"):
      continue
    try:
      with open(os.path.join(cdir, name), encoding="utf-8") as f:
        m = json.load(f)
    except (OSError, ValueError) as e:
      raise Refusal("bad sidecar %s: %s" % (name, e))
    if m.get("set") != set_name:
      continue
    row = {"set": set_name, "cfg": m.get("cfg"), "spot": m.get("spot"), "run": m.get("run"),
           "round": m.get("round"), "session": m.get("session"), "file": m.get("file"),
           "ingested_utc": m.get("ingested_utc", "")}
    cm = load_capture(os.path.join(cdir, str(m.get("file"))))
    if "error" in cm:
      row.update({"frames": 0, "duration_s": 0.0, "avg_fps": float("nan"), "p1_fps": float("nan"),
                  "p01_fps": float("nan"), "present_mode": "n/a", "excluded_reason": cm["error"]})
      excluded.append(row)
      continue
    row.update({"frames": cm["frames"], "duration_s": cm["duration_s"], "avg_fps": cm["avg"],
                "p1_fps": cm["p1"], "p01_fps": cm["p01"], "present_mode": cm["present_mode"],
                "excluded_reason": ""})
    if cm["duration_s"] < min_duration:
      row["excluded_reason"] = "duration<%gs" % min_duration
      excluded.append(row)
    else:
      runs.append(row)
  return runs, excluded


def group(runs, keyfn, metric):
  g = collections.OrderedDict()
  for r in runs:
    g.setdefault(keyfn(r), []).append(r[metric])
  return g


def split_pair(p):
  a, b = p.split("/")
  return a.strip(), b.strip()


# ---------------------------------------------------------------- commands

def cmd_metrics(args):
  for p in args.files:
    m = load_capture(p)
    if "error" in m:
      print("%s: ERROR %s" % (os.path.basename(p), m["error"]))
      continue
    print("%s: frames %d  duration_s %.2f  avg_fps %.2f (%s)  P1 %.2f (%s)  process %s  present_mode %s" % (
        os.path.basename(p), m["frames"], m["duration_s"], m["avg"], r1(m["avg"]), m["p1"], r1(m["p1"]),
        m["process"], m["present_mode"]))
  return 0


def ratio_rows(runs, cfgs, spots, pairs, pool):
  rows = []
  for spot in spots:
    for pair in pairs:
      num, den = split_pair(pair)
      row = {"spot": spot, "pair": pair}
      ok = True
      for metric, key in (("avg_fps", "avg"), ("p1_fps", "p1")):
        a = [r[metric] for r in runs if r["cfg"] == num and r["spot"] == spot]
        b = [r[metric] for r in runs if r["cfg"] == den and r["spot"] == spot]
        if not a or not b:
          ok = False
          break
        ratio = mean(a) / mean(b)
        sp, df = pool[key]
        bnd = band(sp, df, len(a), len(b)) if df else float("nan")
        row[key] = {"ratio": ratio, "band": bnd, "n1": len(a), "n2": len(b),
                    "within_noise": (abs(ratio - 1) <= bnd) if bnd == bnd else None}
      if ok:
        rows.append(row)
  return rows


def write_outputs(prefix, md, csv_rows, csv_cols, js):
  os.makedirs(os.path.dirname(os.path.abspath(prefix)), exist_ok=True)
  with open(prefix + ".md", "w", encoding="utf-8", newline="\n") as f:
    f.write(redact(md))
  with open(prefix + ".csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=csv_cols, extrasaction="ignore")
    w.writeheader()
    for r in csv_rows:
      w.writerow({k: (fmt(v) if isinstance(v, float) else v) for k, v in r.items()})
  with open(prefix + ".json", "w", encoding="utf-8", newline="\n") as f:
    f.write(redact(json.dumps(js, indent=2, sort_keys=False, default=str)))


def yesno(v):
  return "n/a" if v is None else ("yes" if v else "no")


def cmd_report(args, evidence):
  cfgs = args.cfgs.split(",")
  spots = args.spots.split(",")
  pairs = args.pairs.split(",") if args.pairs else []
  runs, excluded = load_set(evidence, args.set, args.min_duration)
  runs = [r for r in runs if r["cfg"] in cfgs and r["spot"] in spots]
  if not runs:
    raise Refusal("no usable captures for set '%s' in %s" % (args.set, evidence))
  pool = {}
  for key, metric in (("avg", "avg_fps"), ("p1", "p1_fps")):
    pool[key] = pooled(group(runs, lambda r: (r["cfg"], r["spot"]), metric))

  md = []
  md.append("# Capture report: set `%s`\n" % args.set)
  md.append("1%% low (P1) is the R-8 quantile (tau 0.01) of per-frame fps over MsBetweenPresents, "
            "the CapFrameX definition (D-09). The guide of %.2f on P1 is a reading aid, not a rule (D-15).\n" % args.guide)
  md.append("## Per-run values\n")
  md.append("| cfg | spot | run | round | frames | duration s | avg fps | P1 fps | P0.1 fps | present mode | file |")
  md.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
  for r in sorted(runs, key=lambda r: (str(r["cfg"]), str(r["spot"]), r["run"] or 0)):
    md.append("| %s | %s | %s | %s | %d | %s | %s | %s | %s | %s | %s |" % (
        r["cfg"], r["spot"], r["run"], r["round"], r["frames"], fmt(r["duration_s"], 1), fmt(r["avg_fps"]),
        fmt(r["p1_fps"]), fmt(r["p01_fps"]), r["present_mode"], r["file"]))
  gstats = []
  for key, metric, label in (("avg", "avg_fps", "Average fps"), ("p1", "p1_fps", "P1 fps")):
    md.append("\n## Group statistics: %s\n" % label)
    md.append("| cfg | spot | n | mean | SD | min | max | relative SD |")
    md.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for (cfg, spot), vals in group(runs, lambda r: (r["cfg"], r["spot"]), metric).items():
      m = mean(vals)
      s = sd(vals)
      md.append("| %s | %s | %d | %s | %s | %s | %s | %s |" % (
          cfg, spot, len(vals), fmt(m), fmt(s), fmt(min(vals)), fmt(max(vals)),
          fmt(s / m, 4) if s == s else "nan"))
      gstats.append({"metric": key, "cfg": cfg, "spot": spot, "n": len(vals), "mean": m, "sd": s,
                     "min": min(vals), "max": max(vals)})
  md.append("\n## Pooled run-to-run noise\n")
  for key, label in (("avg", "average fps"), ("p1", "P1")):
    sp, df = pool[key]
    md.append("- %s: relative SD %s, df %d" % (label, fmt(sp, 4), df))
  rrows = ratio_rows(runs, cfgs, spots, pairs, {k: pool[k] for k in pool})
  md.append("\n## Ratios of group means with the 95%% band\n")
  md.append("A ratio is within noise of 1.0 when |ratio - 1| is not above the band.\n")
  md.append("| spot | pair | metric | ratio | band | within noise of 1.0 | verdict vs guide (P1, denominator A) |")
  md.append("| --- | --- | --- | --- | --- | --- | --- |")
  ratio_json = []
  for row in rrows:
    num, den = split_pair(row["pair"])
    for key, label in (("avg", "avg"), ("p1", "P1")):
      v = row[key]
      verdict = ""
      if key == "p1" and den == "A":
        verdict = guide_verdict(v["ratio"], v["band"], args.guide)
        row["p1_guide_verdict"] = verdict
      md.append("| %s | %s | %s | %s | %s | %s | %s |" % (
          row["spot"], row["pair"], label, fmt(v["ratio"], 4), fmt(v["band"], 4), yesno(v["within_noise"]), verdict))
    ratio_json.append(row)
  rounds = sorted({r["round"] for r in runs if r["round"] is not None})
  if rounds and pairs:
    md.append("\n## Per-round ratios (drift check)\n")
    md.append("| spot | pair | round | avg ratio | P1 ratio |")
    md.append("| --- | --- | --- | --- | --- |")
    for spot in spots:
      for pair in pairs:
        num, den = split_pair(pair)
        for rd in rounds:
          def gm(cfg, metric):
            v = [r[metric] for r in runs if r["cfg"] == cfg and r["spot"] == spot and r["round"] == rd]
            return mean(v) if v else None
          cells = []
          for metric in ("avg_fps", "p1_fps"):
            a, b = gm(num, metric), gm(den, metric)
            cells.append(fmt(a / b, 4) if a and b else "n/a")
          md.append("| %s | %s | %s | %s | %s |" % (spot, pair, rd, cells[0], cells[1]))
  md.append("\n## Present mode per run\n")
  modes = collections.defaultdict(set)
  for r in runs:
    modes[r["cfg"]].add(r["present_mode"])
  for cfg in cfgs:
    if cfg in modes:
      md.append("- %s: %s" % (cfg, ", ".join(sorted(modes[cfg]))))
  if "A" in modes and any(c != "A" and modes[c] != modes["A"] for c in modes):
    md.append("\nNote: A and a Vulkan configuration differ in present mode; MsBetweenPresents may be "
              "measured at different stages (Pitfall 11), so large A-versus-B gaps carry a caveat.")
  md.append("\n## Excluded runs\n")
  if excluded:
    for r in excluded:
      md.append("- %s %s run %s (%s): %s" % (r["cfg"], r["spot"], r["run"], r["file"], r["excluded_reason"]))
  else:
    md.append("None.")
  md.append("")

  cols = ["set", "cfg", "spot", "run", "round", "session", "file", "frames", "duration_s", "avg_fps",
          "p1_fps", "p01_fps", "present_mode", "excluded_reason"]
  js = {"set": args.set, "guide": args.guide, "min_duration": args.min_duration,
        "pooled": {k: {"sp": pool[k][0], "df": pool[k][1]} for k in pool},
        "groups": gstats, "ratios": ratio_json,
        "excluded": [{k: r[k] for k in ("cfg", "spot", "run", "file", "excluded_reason")} for r in excluded]}
  write_outputs(args.out, "\n".join(md), runs + excluded, cols, js)
  print("wrote %s.md, .csv, .json (%d runs, %d excluded)" % (args.out, len(runs), len(excluded)))
  return 0


def cmd_compare(args, evidence):
  try:
    with open(args.noise, encoding="utf-8") as f:
      noise = json.load(f)
    pool = {k: (noise["pooled"][k]["sp"], noise["pooled"][k]["df"]) for k in ("avg", "p1")}
  except (OSError, ValueError, KeyError) as e:
    raise Refusal("bad noise file %s: %s" % (args.noise, e))
  runs, excluded = load_set(evidence, args.set, args.min_duration)
  spots = args.spots.split(",")
  rows = ratio_rows(runs, [args.test, args.ref], spots, ["%s/%s" % (args.test, args.ref)], pool)
  if not rows:
    raise Refusal("no spot has runs for both %s and %s" % (args.test, args.ref))
  md = ["# Comparison: `%s` against `%s`, set `%s`\n" % (args.test, args.ref, args.set),
        "Band from the baseline's pooled noise (sp %s, df %d for avg; sp %s, df %d for P1) with this set's run counts.\n" % (
            fmt(pool["avg"][0], 4), pool["avg"][1], fmt(pool["p1"][0], 4), pool["p1"][1]),
        "| spot | avg ratio | avg band | P1 ratio | P1 band | verdict |", "| --- | --- | --- | --- | --- | --- |"]
  for row in rows:
    ok = row["avg"]["within_noise"] and row["p1"]["within_noise"]
    row["verdict"] = "within noise" if ok else "outside noise"
    md.append("| %s | %s | %s | %s | %s | %s |" % (row["spot"], fmt(row["avg"]["ratio"], 4),
                                               fmt(row["avg"]["band"], 4), fmt(row["p1"]["ratio"], 4),
                                               fmt(row["p1"]["band"], 4), row["verdict"]))
  md.append("\nVerdict is within noise only when both avg and P1 satisfy |ratio - 1| <= band.\n")
  md.append("## Launch order\n")
  for r in sorted(runs, key=lambda r: (r["ingested_utc"], str(r["session"]), r["run"] or 0)):
    if r["cfg"] in (args.test, args.ref):
      md.append("- %s: %s %s run %s round %s" % (r["ingested_utc"], r["cfg"], r["spot"], r["run"], r["round"]))
  md.append("")
  js = {"set": args.set, "test": args.test, "ref": args.ref, "rows": rows}
  write_outputs(args.out, "\n".join(md), runs + excluded,
                ["set", "cfg", "spot", "run", "round", "session", "file", "frames", "duration_s",
                 "avg_fps", "p1_fps", "p01_fps", "present_mode", "excluded_reason"], js)
  print("wrote %s.md, .csv, .json" % args.out)
  return 0


# ---------------------------------------------------------------- selftest

def _write_capture(path, ms, pm=None, process="swtor.exe"):
  cd = {"TimeInSeconds": [sum(ms[:i + 1]) / 1000.0 for i in range(len(ms))], "MsBetweenPresents": ms}
  if pm is not None:
    cd["PresentMode"] = pm
  with open(path, "w", encoding="utf-8") as f:
    json.dump({"Info": {"ProcessName": process}, "Runs": [{"CaptureData": cd}]}, f)


def selftest():
  fails = []

  def check(name, got, want):
    if got != want:
      fails.append("%s: got %r want %r" % (name, got, want))

  tmp = tempfile.mkdtemp(prefix="acself_")
  try:
    # formulas
    ms = [5.0] * 99 + [10.0, 0.0]
    p = os.path.join(tmp, "fx.json")
    _write_capture(p, ms, pm=[4] * 90 + [8] * 11)
    m = load_capture(p)
    check("frames", m["frames"], 100)
    check("avg", round(m["avg"], 2), 198.02)
    check("p1", round(m["p1"], 2), 133.67)
    check("avg r1", r1(m["avg"]), "198.0")
    check("r1 half up", r1(0.25), "0.3")
    check("present dominant", m["present_mode"], "4")
    _write_capture(p, ms)
    check("present n/a", load_capture(p)["present_mode"], "n/a")
    sp, df = pooled({("A", "x"): [100, 102, 98]})
    check("pooled sp", round(sp, 4), 0.0200)
    check("pooled df", df, 2)
    check("t95(2)", t95(2), 4.303)
    check("band", round(band(sp, 2, 3, 3), 4), 0.0703)
    check("t95(11)", t95(11), t95(10))
    check("t95(11) value", t95(11), 2.228)
    check("verdict below", guide_verdict(0.80, 0.05, 0.90), "below guide")
    check("verdict above", guide_verdict(0.95, 0.03, 0.90), "above guide")
    check("verdict inconclusive", guide_verdict(0.91, 0.03, 0.90), "inconclusive")
    # missing key is reported, not a crash
    with open(p, "w") as f:
      json.dump({"Runs": [{"CaptureData": {}}]}, f)
    check("missing key", load_capture(p).get("error"), "missing key MsBetweenPresents")

    # report on a fixture evidence folder
    ev = os.path.join(tmp, "ev")
    cdir = os.path.join(ev, "captures")
    os.makedirs(cdir)
    n = 0
    for cfg, base in (("A", 5.0), ("B", 6.0)):
      for spot in ("fleet", "dummy"):
        for run in (1, 2, 3):
          n += 1
          scale = 1.0 + 0.01 * run
          frames = [base * scale] * int(61000 / (base * scale))
          name = "%s_%s_r%02d__cap%d.json" % (cfg, spot, run, n)
          _write_capture(os.path.join(cdir, name), frames, pm=[4] * len(frames) if cfg == "A" else [8] * len(frames))
          with open(os.path.join(cdir, name[:-5] + ".meta.json"), "w") as f:
            json.dump({"set": "baseline", "cfg": cfg, "spot": spot, "run": run, "round": 1,
                       "session": "s%d" % n, "file": name, "ingested_utc": "2026-01-01T00:00:%02dZ" % n}, f)
    short = "A_fleet_r04__short.json"
    _write_capture(os.path.join(cdir, short), [5.0] * 6000)
    with open(os.path.join(cdir, short[:-5] + ".meta.json"), "w") as f:
      json.dump({"set": "baseline", "cfg": "A", "spot": "fleet", "run": 4, "round": 1, "session": "s",
                 "file": short, "ingested_utc": "x"}, f)
    pre = os.path.join(tmp, "out", "rep")
    ns = argparse.Namespace(set="baseline", cfgs="A,B", spots="fleet,dummy", pairs="B/A", guide=0.90,
                            min_duration=59.5, out=pre)
    cmd_report(ns, ev)
    md = open(pre + ".md", encoding="utf-8").read()
    js = json.load(open(pre + ".json", encoding="utf-8"))
    check("md has P1", "P1" in md, True)
    check("md has within noise", "within noise" in md, True)
    check("md excluded reason", "duration<59.5s" in md, True)
    check("md present note", "Pitfall 11" in md, True)
    check("json pooled df", js["pooled"]["avg"]["df"], 8)
    check("csv rows", len(open(pre + ".csv", encoding="utf-8").read().strip().splitlines()), 1 + 12 + 1)
    check("ratio ~ 0.833", round(js["ratios"][0]["avg"]["ratio"], 3), 0.833)
    check("guide verdict present", js["ratios"][0].get("p1_guide_verdict") in
          ("below guide", "above guide", "inconclusive"), True)
    # compare
    ns = argparse.Namespace(set="baseline", test="B", ref="A", spots="fleet", noise=pre + ".json",
                            min_duration=59.5, out=os.path.join(tmp, "out", "cmp"))
    cmd_compare(ns, ev)
    check("compare md", "Launch order" in open(os.path.join(tmp, "out", "cmp.md"), encoding="utf-8").read(), True)
  except Exception as e:  # selftest must report, not crash
    fails.append("exception: %r" % (e,))
  finally:
    shutil.rmtree(tmp, ignore_errors=True)
  if fails:
    for f in fails:
      print("FAIL " + f)
    return 1
  print("SELFTEST PASS")
  return 0


# ---------------------------------------------------------------- main

def main(argv=None):
  common = argparse.ArgumentParser(add_help=False)
  common.add_argument("--data-root", default=os.environ.get("SWTOR_DATA_ROOT", DEFAULT_DATA_ROOT))
  common.add_argument("--evidence", default=None)
  common.add_argument("--game-dir", default=os.environ.get(
      "SWTOR_RETAILCLIENT", r"D:\Star Wars - The Old Republic\swtor\retailclient"))
  common.add_argument("--repo-evidence", default=None)
  ap = argparse.ArgumentParser(description="CapFrameX analysis for the SWTOR fork baseline")
  sub = ap.add_subparsers(dest="cmd", required=True)
  p = sub.add_parser("metrics", parents=[common], help="average fps and P1 of capture files")
  p.add_argument("files", nargs="+")
  p = sub.add_parser("report", parents=[common], help="tables for one capture set")
  p.add_argument("--set", required=True)
  p.add_argument("--cfgs", default="A,B,C")
  p.add_argument("--spots", default="fleet,dummy,foliage")
  p.add_argument("--pairs", default="B/A,C/A,C/B")
  p.add_argument("--guide", type=float, default=0.90)
  p.add_argument("--min-duration", type=float, default=59.5)
  p.add_argument("--out", required=True)
  p = sub.add_parser("compare", parents=[common], help="test against reference with baseline noise")
  p.add_argument("--set", required=True)
  p.add_argument("--test", required=True)
  p.add_argument("--ref", required=True)
  p.add_argument("--spots", default="fleet")
  p.add_argument("--noise", required=True)
  p.add_argument("--min-duration", type=float, default=59.5)
  p.add_argument("--out", required=True)
  sub.add_parser("selftest", parents=[common], help="check the formulas and the report writer")
  args = ap.parse_args(argv)
  evidence = args.evidence or os.path.join(args.data_root, "evidence", "phase01")
  try:
    if args.cmd == "metrics":
      return cmd_metrics(args)
    if args.cmd == "report":
      return cmd_report(args, evidence)
    if args.cmd == "compare":
      return cmd_compare(args, evidence)
    return selftest()
  except Refusal as e:
    print("REFUSED: %s" % e)
    return 2


if __name__ == "__main__":
  sys.exit(main())
