# SPDX-License-Identifier: Apache-2.0
"""Download the model matrix from ModelScope (default) or Hugging Face."""
import argparse, json, os, sys, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HOSTS = {
    "modelscope": "https://www.modelscope.cn/models/{repo}/resolve/master/{path}",
    "hf-mirror": "https://hf-mirror.com/{repo}/resolve/main/{path}",
    "hf": "https://huggingface.co/{repo}/resolve/main/{path}",
}


def download(url, dest, size=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and (size is None or dest.stat().st_size == size):
        print(f"skip {dest.name} ({dest.stat().st_size} bytes)")
        return
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"get  {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "bench-download/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(tmp, "wb") as f:
        total = int(resp.headers.get("Content-Length") or 0)
        got = 0
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)
            got += len(chunk)
            if total:
                print(f"\r  {got/1048576:.0f}/{total/1048576:.0f} MiB", end="", flush=True)
    print()
    if size is not None and tmp.stat().st_size != size:
        raise SystemExit(f"size mismatch for {dest.name}: {tmp.stat().st_size} != {size}")
    os.replace(tmp, dest)
    print(f"saved {dest} ({dest.stat().st_size} bytes)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=sorted(HOSTS), default="modelscope")
    ap.add_argument("--only", default="", help="substring of the model label")
    ap.add_argument("--manifest", default=str(BASE / "models.json"))
    args = ap.parse_args()
    models = json.loads(Path(args.manifest).read_text(encoding="utf-8"))["models"]
    for m in models:
        if args.only and args.only.lower() not in m["label"].lower():
            continue
        local = m.get("local_path")
        if local:
            lp = Path(local)
            if lp.exists() and lp.stat().st_size == m["size_bytes"]:
                print(f"skip {m['label']}: local_path already complete")
                continue
        src = m["source"]
        folder = src.get("dir", "")
        files = [(src["file"], m["size_bytes"])]
        for extra in m.get("extra_files", []):
            files.append((extra["file"], extra.get("size_bytes")))
        for name, size in files:
            rel = f"{folder}/{name}" if folder else name
            url = HOSTS[args.source].format(repo=src["repo"], path=rel)
            dest = BASE / m["dest"] if name == src["file"] else (BASE / m["dest"]).parent / name
            download(url, dest, size)


if __name__ == "__main__":
    main()
