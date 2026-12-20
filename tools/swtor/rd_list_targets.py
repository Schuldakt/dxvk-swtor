"""List the render-target candidates of the open RenderDoc capture with their sample counts.

Plan 01-01, BASE-01 premise sweep (D-05, D-07, D-08). Run it inside RenderDoc with a
capture open: Window > Python Shell, then paste this file or load it on the Run Scripts
tab. It does nothing useful outside RenderDoc.

For every texture that can be a colour or depth target, or that has more than one sample,
it prints one line: resource name, width x height, format, samples, creation flags in hex.
Largest pixel area first, so the main scene target is near the top. The same lines are
written to OUT_PATH.

UNTESTED until the first capture (RESEARCH assumption A16). The names used here
(GetTextures, GetResourceName, creationFlags, TextureCategory.ColorTarget and DepthTarget,
msSamp, format.Name) come from the RenderDoc Python API documentation, not from a run.
When one is missing the script prints its name and carries on, so a partial listing is
still produced. Pass that message on instead of fixing the script by hand.
"""
import os

try:
  import renderdoc as rd
except ImportError:
  rd = None  # not inside RenderDoc; only a syntax check of this file runs without it

# Replace LABEL with the AA level label before each run, for example aa-off or aa-high,
# so the file name matches the capture: aa-<label>_textures.txt.
OUT_PATH = "D:/dxvk-swtor-data/evidence/phase01/base01/aa-LABEL_textures.txt"

_reported = set()


def attr(obj, name, default=None):
  """Read obj.name. A missing attribute is reported once by name and replaced by default."""
  try:
    return getattr(obj, name)
  except AttributeError:
    if name not in _reported:
      _reported.add(name)
      print("missing attribute: %s" % name)
    return default


def to_int(value, default=0):
  try:
    return int(value)
  except (TypeError, ValueError):
    return default


def has_flag(flags, name):
  """True when the TextureCategory flag called name (ColorTarget, DepthTarget) is set."""
  if rd is None:
    return False
  wanted = attr(rd.TextureCategory, name)
  if wanted is None:
    return False
  try:
    return bool(int(flags) & int(wanted))
  except (TypeError, ValueError):
    try:
      return bool(flags & wanted)
    except TypeError:
      print("cannot test flag %s on %r" % (name, flags))
      return False


def fetch_textures():
  """Returns (textures, name_of). Tries the CaptureContext route, then the replay controller."""
  try:
    return list(pyrenderdoc.GetTextures()), pyrenderdoc.GetResourceName
  except AttributeError as err:
    print("missing attribute on pyrenderdoc: %s; trying the replay controller instead" % err)
  box = {}

  def on_replay(controller):
    box["textures"] = list(controller.GetTextures())
    box["names"] = dict((str(res.resourceId), res.name) for res in controller.GetResources())

  pyrenderdoc.Replay().BlockInvoke(on_replay)
  names = box.get("names", {})
  return box.get("textures", []), (lambda rid: names.get(str(rid), str(rid)))


def collect_rows(textures, name_of):
  rows = []
  for tex in textures:
    flags = attr(tex, "creationFlags", 0)
    samples = to_int(attr(tex, "msSamp", 1), 1)
    is_target = has_flag(flags, "ColorTarget") or has_flag(flags, "DepthTarget")
    if not (is_target or samples > 1):
      continue
    width = to_int(attr(tex, "width", 0))
    height = to_int(attr(tex, "height", 0))
    fmt = attr(tex, "format")
    name_fn = getattr(fmt, "Name", None)
    fmt_name = name_fn() if callable(name_fn) else str(fmt)
    rows.append((width * height, str(name_of(attr(tex, "resourceId"))), width, height, fmt_name, samples,
                 to_int(flags)))
  rows.sort(key=lambda row: row[0], reverse=True)
  return rows


def write_report(lines):
  if "LABEL" in OUT_PATH:
    print("OUT_PATH still contains LABEL; edit it at the top of the script, no file written")
    return
  try:
    folder = os.path.dirname(OUT_PATH)
    if folder and not os.path.isdir(folder):
      os.makedirs(folder)
    with open(OUT_PATH, "w") as handle:
      handle.write("\n".join(lines) + "\n")
    print("wrote %s" % OUT_PATH)
  except (IOError, OSError) as err:
    print("could not write %s: %s" % (OUT_PATH, err))


def main():
  textures, name_of = fetch_textures()
  rows = collect_rows(textures, name_of)
  lines = ["# %d textures in the capture, %d colour/depth targets or multisampled; largest first"
           % (len(textures), len(rows)),
           "# columns: resource name, width x height, format, sample count, creation flags"]
  for _, name, width, height, fmt_name, samples, flags in rows:
    lines.append("%-44s %5dx%-5d %-24s samples=%d flags=0x%x" % (name, width, height, fmt_name, samples, flags))
  if not rows:
    lines.append("# no candidates found: is a capture loaded, or do the API names differ? see messages above")
  for line in lines:
    print(line)
  write_report(lines)


if "pyrenderdoc" in globals():
  main()
else:
  print("This script runs inside RenderDoc: Window > Python Shell, with a capture open.")
