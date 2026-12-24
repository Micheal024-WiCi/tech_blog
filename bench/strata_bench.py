# SPDX-License-Identifier: Apache-2.0
"""Benchmark Qwen4-35B-A3B on a Strata server with the same prompts as bench.py.

Strata (Niko1221/Strata) launches a model-specific engine through `strata.cmd launch`
and reports llama.cpp-style `timings` in each /v1/chat/completions response, so all
throughput numbers here are server-reported.

Environment:
  STRATA_APP         directory holding bin/strata.cmd (the unpacked Strata release)
  STRATA_MODEL_PATH  folder with the GGUF shards (UD-Q4_K_M here)
  STRATA_DATA_DIR    Strata data dir (packs, engine downloads); default BASE/strata-data
  STRATA_PORT        default 8091
  STRATA_PROCESSES   engine process name(s) for the memory reading, default "strata"
  STRATA_OUT         output CSV, default BASE/strata_results.csv
  STRATA_THINKING    "off" (default) or "on"; off matches the direct-answer setup of the other engines
"""
import csv, json, os, subprocess, sys, time, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

STRATA_APP = os.environ.get("STRATA_APP", "")
MODEL_PATH = os.environ.get("STRATA_MODEL_PATH", "")
DATA_DIR = os.environ.get("STRATA_DATA_DIR") or str(BASE / "strata-data")
PORT = int(os.environ.get("STRATA_PORT", "8091"))
PROCESSES = [p.strip() for p in os.environ.get("STRATA_PROCESSES", "strata").split(",") if p.strip()]
OUT = os.environ.get("STRATA_OUT") or str(BASE / "strata_results.csv")
THINKING = os.environ.get("STRATA_THINKING", "off")
URL = f"http://127.0.0.1:{PORT}"
LABEL = "Qwen4-35B-A3B UD-Q4_K_M"
FIELDS = ["model", "engine", "load_s", "peak_mem_gb", "math_prompt_tokens", "math_prefill_tok_s",
          "math_ttft_s", "math_decode_tok_s", "long_prompt_tokens", "long_prefill_tok_s",
          "code_decode_tok_s", "math_answer", "code_answer"]

NONCE = str(int(time.time()))
_d = json.loads((BASE / "prompts.json").read_text(encoding="utf-8"))
MATH = _d["math"]
MATH_TTFT = _d["math_ttft"].replace("{nonce}", NONCE)
LONG = _d["long_prefix"].replace("{nonce}", NONCE) + _d["long_body"] * int(_d["long_repeat"])
CODE = _d["code"]


def post(path, payload, timeout=1800):
    req = urllib.request.Request(URL + path, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)


def health():
    try:
        with urllib.request.urlopen(URL + "/health", timeout=2) as r:
            h = json.load(r)
        return bool(h.get("loaded")) and h.get("status") == "ok"
    except Exception:
        return False


def mem_gb(names):
    """Working set of the engine process(es); mmap/streamed weights may be under-counted."""
    if os.name == "nt":
        ps = ("$s=0; " + " ".join(
            f"$s += (Get-Process -Name {n} -ErrorAction SilentlyContinue | Measure-Object WorkingSet64 -Sum).Sum;"
            for n in names) + "[math]::Round($s/1GB,2)")
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                             capture_output=True, text=True).stdout.strip()
    else:
        out = subprocess.run(["pgrep", "-f", names[0]], capture_output=True, text=True).stdout.split()
        try:
            out = round(sum(int(Path(f"/proc/{p}/statm").read_text().split()[1]) * 4096 for p in out) / 1024**3, 2)
        except Exception:
            return None
    try:
        return float(out)
    except ValueError:
        return None


def strata_cmd(*args):
    cmd = Path(STRATA_APP) / "bin" / ("strata.cmd" if os.name == "nt" else "strata")
    return [str(cmd), *args]


def stop():
    subprocess.run(strata_cmd("launch", "--stop"), cwd=STRATA_APP, capture_output=True)


def stream(payload):
    start = time.perf_counter(); first = None; text = ""; reasoning = ""
    with post("/v1/chat/completions", payload) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            body = line[5:].strip()
            if body == "[DONE]":
                break
            obj = json.loads(body)
            ch = obj.get("choices") or []
            d = ch[0].get("delta", {}) if ch else {}
            if d.get("content"):
                if first is None:
                    first = time.perf_counter()
                text += d["content"]
            if d.get("reasoning_content"):
                reasoning += d["reasoning_content"]
    return (first - start) if first else None, text, reasoning


def main():
    if not STRATA_APP or not MODEL_PATH:
        sys.exit("set STRATA_APP (dir with bin/strata.cmd) and STRATA_MODEL_PATH (GGUF folder)")
    stop(); time.sleep(2)
    log = open(BASE / "serve_strata.log", "wb")
    t0 = time.perf_counter()
    proc = subprocess.Popen(strata_cmd("launch", "--model-path", MODEL_PATH, "--vision", "off",
                                       "--thinking", THINKING, "--context", "4096", "--yes", "--no-tui",
                                       "--port", str(PORT), "--data-dir", DATA_DIR),
                            cwd=STRATA_APP, stdout=log, stderr=subprocess.STDOUT)
    try:
        load_s = None
        while time.perf_counter() - t0 < 900:
            if health():
                load_s = time.perf_counter() - t0
                break
            time.sleep(0.5)
        if load_s is None:
            raise TimeoutError("Strata did not become ready within 900 s")

        def payload(content, max_tokens, stream_flag):
            return {"model": "qwen4-35b-a3b-ud-q4_k_m", "messages": [{"role": "user", "content": content}],
                    "temperature": 0, "max_tokens": max_tokens, "stream": stream_flag}

        mem = mem_gb(PROCESSES)
        with post("/v1/chat/completions", payload(MATH, 64, False)) as r:
            obj = json.load(r)
        tm = obj.get("timings", {})
        answer = obj["choices"][0]["message"]["content"].strip()
        ttft, text, reasoning = stream(payload(MATH_TTFT, 64, True))
        with post("/v1/chat/completions", payload(LONG, 8, False)) as r:
            lt = json.load(r).get("timings", {})
        with post("/v1/chat/completions", payload(CODE, 128, False)) as r:
            cobj = json.load(r)
        ct = cobj.get("timings", {})
        row = {
            "model": LABEL, "engine": "strata",
            "load_s": round(load_s, 2), "peak_mem_gb": mem,
            "math_prompt_tokens": tm.get("prompt_n"),
            "math_prefill_tok_s": round(tm.get("prompt_per_second", 0), 2),
            "math_ttft_s": round(ttft, 3) if ttft else None,
            "math_decode_tok_s": round(tm.get("predicted_per_second", 0), 2),
            "long_prompt_tokens": lt.get("prompt_n"),
            "long_prefill_tok_s": round(lt.get("prompt_per_second", 0), 2),
            "code_decode_tok_s": round(ct.get("predicted_per_second", 0), 2),
            "math_answer": answer[:80].replace("\n", " "),
            "code_answer": cobj["choices"][0]["message"]["content"].strip()[:80].replace("\n", " "),
        }
        exists = os.path.exists(OUT)
        with open(OUT, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if not exists:
                w.writeheader()
            w.writerow(row)
        print(json.dumps(row, ensure_ascii=False, indent=1))
        print("ttft stream:", repr(text[:40]), "| reasoning:", repr(reasoning[:40]))
    finally:
        log.close()
        stop()


if __name__ == "__main__":
    main()
