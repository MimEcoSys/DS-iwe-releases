"""Independent manifest check: hashes, duplicates, deprecated overlap, undelivered tracked files."""
import hashlib, json, os, sys

root = sys.argv[1]
m = json.load(open(os.path.join(root, "update-manifest.json"), encoding="utf-8"))
files = m["files"]
print("version", m["version"], "schema", m.get("schema_version"), "files", len(files),
      "deprecated", len(m.get("deprecated_files", [])))
print("manifest sha256", hashlib.sha256(open(os.path.join(root, "update-manifest.json"), "rb").read()).hexdigest())
paths = [f["path"] for f in files]
print("duplicates", len(paths) - len(set(paths)))
bad = missing = 0
for f in files:
    p = os.path.join(root, f["path"])
    if not os.path.isfile(p):
        missing += 1; print("MISSING", f["path"]); continue
    if hashlib.sha256(open(p, "rb").read()).hexdigest() != f["sha256"]:
        bad += 1; print("HASH", f["path"])
print("missing", missing, "hash mismatches", bad)
dep = m.get("deprecated_files", [])
dep_paths = set(d["path"] if isinstance(d, dict) else d for d in dep)
print("delivered AND deprecated", sorted(dep_paths & set(paths)))
tracked = []
for d, dirs, fs in os.walk(root):
    dirs[:] = [x for x in dirs if x != ".git"]
    for f in fs:
        tracked.append(os.path.relpath(os.path.join(d, f), root))
undelivered = sorted(set(tracked) - set(paths))
print("tree files", len(tracked), "not in manifest", len(undelivered))
top = {}
for p in undelivered:
    top[p.split("/")[0]] = top.get(p.split("/")[0], 0) + 1
print(top)
links = [p for p in tracked if os.path.islink(os.path.join(root, p))]
print("symlinks in tree", links)
print("keys of a file entry", sorted({k for f in files for k in f}))
