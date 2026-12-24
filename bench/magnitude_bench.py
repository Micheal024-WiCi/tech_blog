# SPDX-License-Identifier: Apache-2.0
"""Benchmark Qwen4-35B-A3B on a running Magnitude server with the same prompts as bench.py.

Magnitude (magnitudedev/magnitude) serves an OpenAI-compatible API and reports
llama.cpp-style `timings` (prompt_n, prompt_per_second, predicted_per_second,
time_to_first_token_ms) in every non-streaming response, so all throughput numbers
here are server-reported. Load time is not in the API: start the model yourself and
pass how long it took via MAGNITUDE_LOAD_S (or read it from
`%USERPROFILE%\\.magnitude\\logs\\inference.log`: "loading" -> "model ready").

Setup:
  1. magnitude serve                       (starts http://127.0.0.1:10100)
  2. magnitude models folders add <dir>    (the folder with the GGUF shards)
  3. magnitude models load <model-id>      (async; wait for "Active model" in `magnitude status`)
  4. python magnitude_bench.py

Environment:
  MAGNITUDE_URL      default http://127.0.0.1:10100/inference/v1
  MAGNITUDE_MODEL    default local:qwen4-35b-a3b-q4_k_m:fa33852bdc3c (see /models)
  MAGNITUDE_OUT      output CSV, default BASE/magnitude_results.csv
  MAGNITUDE_LOAD_S   load seconds for the CSV (optional)
  MAGNITUDE_PROCESSES process name(s) for the memory reading, default "magnitude-inference"
"""
import csv, json, os, subprocess, sys, time, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

URL = os.environ.get("MAGNITUDE_URL", "http://127.0.0.1:10100/inference/v1").rstrip("/")
MODEL = os.environ.get("MAGNITUDE_MODEL", "local:qwen4-35b-a3b-q4_k_m:fa33852bdc3c")
OUT = os.environ.get("MAGNITUDE_OUT") or str(BASE / "magnitude_results.csv")
LOAD_S = os.environ.get("MAGNITUDE_LOAD_S") or None
PROCESSES = [p.strip() for p in os.environ.get("MAGNITUDE_PROCESSES", "magnitude-inference").split(",") if p.strip()]
LABEL = "Qwen4-35B-A3B UD-Q4_K_M"
FIELDS = ["model", "engine", "load_s", "peak_mem_gb", "math_prompt_tokens", "math_prefill_tok_s",
          "math_ttft_s", "math_decode_tok_s", "long_prompt_tokens", "long_prefill_tok_s",
          "code_decode_tok_s", "math_answer", "code_answer"]

NONCE = str(int(time.time()))
_d = json.loads((BASE / "prompts.json").read_text(encoding="utf-8"))
MATH, LONG, CODE = _d["math"], _d["long_prefix"].replace("{nonce}", NONCE) + _d["long_body"] * int(_d["long_repeat"]), _d["code"]


def post(path, payload, timeout=1800):
    req = urllib.request.Request(URL + path, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)


def payload(content, max_tokens, stream):
    return {"model": MODEL, "messages": [{"role": "user", "content": content}],
            "temperature": 0, "max_tokens": max_tokens, "stream": stream,
            # Magnitude thinks by default; "none" matches the direct-answer setup of the other engines.
            "reasoning_effort": "none"}


def mem_gb():
    ps = ("$s=0; " + " ".join(f"$s += (Get-Process -Name '{n}' -ErrorAction SilentlyContinue | "
                              "Measure-Object WorkingSet64 -Sum).Sum;" for n in PROCESSES)
          + "[math]::Round($s/1GB,2)")
    try:
        return float(subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                                    capture_output=True, text=True).stdout.strip())
    except ValueError:
        return None


def stream(payload, timeout=1800):
    start = time.perf_counter(); first = None; text = ""
    with post("/chat/completions", payload, timeout) as r:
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
    return (first - start) if first else None, text


def main():
    mem = mem_gb()
    with post("/chat/completions", payload(MATH, 64, False)) as r:
        obj = json.load(r)
    tm = obj.get("timings", {})
    answer = (obj["choices"][0]["message"].get("content") or "").strip()
    ttft, _ = stream(payload(_d["math_ttft"].replace("{nonce}", NONCE), 64, True))
    with post("/chat/completions", payload(LONG, 8, False)) as r:
        lobj = json.load(r)
    lt = lobj.get("timings", {})
    with post("/chat/completions", payload(CODE, 128, False)) as r:
        cobj = json.load(r)
    ct = cobj.get("timings", {})
    row = {"model": LABEL, "engine": "magnitude", "load_s": LOAD_S, "peak_mem_gb": mem,
           "math_prompt_tokens": tm.get("prompt_n"), "math_prefill_tok_s": round(tm.get("prompt_per_second", 0), 2),
           "math_ttft_s": round(ttft, 3) if ttft else None,
           "math_decode_tok_s": round(tm.get("predicted_per_second", 0), 2),
           "long_prompt_tokens": lt.get("prompt_n"), "long_prefill_tok_s": round(lt.get("prompt_per_second", 0), 2),
           "code_decode_tok_s": round(ct.get("predicted_per_second", 0), 2),
           "math_answer": answer[:80].replace("\n", " "),
           "code_answer": cobj["choices"][0]["message"].get("content", "").strip()[:80].replace("\n", " ")}
    exists = os.path.exists(OUT)
    with open(OUT, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if not exists:
            w.writeheader()
        w.writerow(row)
    print(json.dumps(row, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
