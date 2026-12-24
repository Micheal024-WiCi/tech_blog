# SPDX-License-Identifier: Apache-2.0
"""Benchmark Mistral 5 Nano (nemochonk) on an already-running InferSSD server with the bench.py prompts.

Mistral 5 Nano's chat template always thinks: `reasoning_effort` accepts low/high/max (default
high) and llama.cpp reports `turns thinking off = 0`. This script sends `reasoning_effort`
(default "low" = shortest thinking) and records the TTFT as the first *content* chunk, i.e. after
any reasoning streamed in `reasoning_content`. Throughput comes from the server's `timings`.

Setup:
  1. python patch_nemochonk_template.py <model.gguf>      (once; InferSSD rejects the template's -1)
  2. inferssd serve -m <model.gguf> --port 8080 --context 4096
  3. python mistral5_bench.py

Environment:
  INFERSSD_URL    default http://127.0.0.1:8080
  INFERSSD_EFFORT "low" (default), "high", or "" to omit the field
  MISTRAL_OUT     output CSV, default BASE/mistral5_results.csv
  MISTRAL_LOAD_S  load seconds for the CSV (e.g. 10.1; read `main: loading model` -> `model loaded`)
  MISTRAL_LABEL   model label, default "Mistral-5-Nano-95B-A7B UD-IQ2_XXS"
"""
import csv, json, os, subprocess, sys, time, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

URL = os.environ.get("INFERSSD_URL", "http://127.0.0.1:8080").rstrip("/")
EFFORT = os.environ.get("INFERSSD_EFFORT", "low")
OUT = os.environ.get("MISTRAL_OUT") or str(BASE / "mistral5_results.csv")
LOAD_S = os.environ.get("MISTRAL_LOAD_S") or None
LABEL = os.environ.get("MISTRAL_LABEL", "Mistral-5-Nano-95B-A7B UD-IQ2_XXS")
PROCESSES = [p.strip() for p in os.environ.get("MISTRAL_PROCESSES", "inferssd-server").split(",") if p.strip()]
FIELDS = ["model", "engine", "load_s", "peak_mem_gb", "math_prompt_tokens", "math_prefill_tok_s",
          "math_ttft_s", "math_decode_tok_s", "long_prompt_tokens", "long_prefill_tok_s",
          "code_decode_tok_s", "math_answer", "code_answer"]

NONCE = str(int(time.time()))
_d = json.loads((BASE / "prompts.json").read_text(encoding="utf-8"))
MATH = _d["math"]
MATH_TTFT = _d["math_ttft"].replace("{nonce}", NONCE)
LONG = _d["long_prefix"].replace("{nonce}", NONCE) + _d["long_body"] * int(_d["long_repeat"])
CODE = _d["code"]


def post(path, payload, timeout=3600):
    req = urllib.request.Request(URL + path, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)


def mem_gb():
    ps = ("$s=0; " + " ".join(f"$s += (Get-Process -Name '{n}' -ErrorAction SilentlyContinue | "
                              "Measure-Object WorkingSet64 -Sum).Sum;" for n in PROCESSES)
          + "[math]::Round($s/1GB,2)")
    try:
        return float(subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                                    capture_output=True, text=True).stdout.strip())
    except ValueError:
        return None


def req(content, max_tokens, stream=False):
    body = {"model": "local", "messages": [{"role": "user", "content": content}],
            "temperature": 0, "max_tokens": max_tokens, "stream": stream}
    if EFFORT:
        body["reasoning_effort"] = EFFORT
    return body


def stream_ttft(payload, timeout=3600):
    start = time.perf_counter(); first = None
    with post("/v1/chat/completions", payload, timeout) as r:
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
    return (first - start) if first else None


def main():
    mem = mem_gb()
    with post("/v1/chat/completions", req(MATH, 64)) as r:
        obj = json.load(r)
    tm = obj.get("timings", {})
    answer = (obj["choices"][0]["message"].get("content") or "").strip()
    ttft = stream_ttft(req(MATH_TTFT, 64, True))
    with post("/v1/chat/completions", req(LONG, 8)) as r:
        lobj = json.load(r)
    lt = lobj.get("timings", {})
    with post("/v1/chat/completions", req(CODE, 128)) as r:
        cobj = json.load(r)
    ct = cobj.get("timings", {})
    row = {"model": LABEL, "engine": "inferssd", "load_s": LOAD_S, "peak_mem_gb": mem,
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
