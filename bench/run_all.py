# SPDX-License-Identifier: Apache-2.0
"""Run the model matrix on InferSSD and Ollama, appending to results.csv."""
import argparse, json, os, subprocess, sys, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
BENCH = BASE / "bench.py"
sys.path.insert(0, str(BASE))
from bench import OLLAMA  # noqa: E402  (resolved once from OLLAMA_EXE / PATH)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def resolve(m):
    """Prefer an existing local_path if the manifest has one, else the shared dest under bench/."""
    local = m.get("local_path")
    if local:
        p = Path(local)
        if p.exists():
            return p
    return BASE / m["dest"]


def run(cmd, dry):
    print("+", " ".join(str(c) for c in cmd))
    if not dry:
        subprocess.run(cmd, check=True)


def ollama_up():
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/version", timeout=3):
            return True
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="substring of the model label")
    ap.add_argument("--engine", choices=["both", "inferssd", "ollama"], default="both")
    ap.add_argument("--context", type=int, default=4096)
    ap.add_argument("--manifest", default=str(BASE / "models.json"))
    ap.add_argument("--out", default=str(BASE / "results.csv"))
    ap.add_argument("--dry-run", action="store_true", help="print what would run, touch nothing")
    args = ap.parse_args()
    models = json.loads(Path(args.manifest).read_text(encoding="utf-8"))["models"]
    if args.engine in ("both", "ollama") and not ollama_up() and not args.dry_run:
        raise SystemExit("Ollama API is not reachable on 127.0.0.1:11434. Start Ollama first.")
    for m in models:
        if args.only and args.only.lower() not in m["label"].lower():
            continue
        path = resolve(m)
        if not path.exists():
            print(f"skip {m['label']}: missing {path} (run download.py)")
            continue
        if args.engine in ("both", "inferssd"):
            run([sys.executable, "-I", str(BENCH), "--engine", "inferssd", "--model", str(path),
                 "--label", m["label"], "--port", "8080", "--context", str(args.context), "--out", args.out],
                args.dry_run)
        if args.engine in ("both", "ollama"):
            name = m.get("ollama_model")
            if not name:
                print(f"skip ollama for {m['label']}: {m.get('ollama_note', 'no ollama model')}")
                continue
            mf = BASE / "Modelfiles" / (name + ".Modelfile")
            if not args.dry_run:
                mf.parent.mkdir(exist_ok=True)
                mf.write_text(f'FROM "{path}"\n', encoding="utf-8")
            run([OLLAMA, "create", name, "-f", str(mf)], args.dry_run)
            run([sys.executable, "-I", str(BENCH), "--engine", "ollama", "--model", name,
                 "--label", m["label"], "--port", "11434", "--context", str(args.context), "--out", args.out],
                args.dry_run)


if __name__ == "__main__":
    main()
