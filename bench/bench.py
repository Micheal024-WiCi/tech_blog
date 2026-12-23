# SPDX-License-Identifier: Apache-2.0
"""Benchmark one GGUF model on InferSSD and/or Ollama with fixed prompts."""
import argparse, csv, json, os, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def find_exe(env, names, fallbacks=()):
    """Locate an executable: environment variable first, then PATH, then known install paths."""
    override = os.environ.get(env)
    if override:
        return override
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    for path in fallbacks:
        if path and Path(path).exists():
            return str(path)
    return names[0]


_local = os.environ.get("LOCALAPPDATA", "")
INFERSSD = find_exe("INFERSSD_EXE", ["inferssd"], [
    os.path.join(_local, r"inferssd\current\bin\inferssd.exe") if _local else "",
    "/usr/local/bin/inferssd",
])
RESOURCES = os.environ.get("INFERSSD_RESOURCES") or (
    str(Path(INFERSSD).resolve().parent.parent / "engine-resources.json")
    if os.path.isfile(INFERSSD) else "")
OLLAMA = find_exe("OLLAMA_EXE", ["ollama"], [
    os.path.join(_local, r"Programs\Ollama\ollama.exe") if _local else "",
    "/usr/local/bin/ollama",
    "/Applications/Ollama.app/Contents/Resources/ollama",
])
# Colibri release archive directory (contains the `coli` launcher and engine binaries).
COLI_HOME = os.environ.get("COLI_HOME", "")
COLI_PYTHON = os.environ.get("COLI_PYTHON", sys.executable)
# Engine binary for the Qwen4-35B-A3B GGUF. Override with COLI_PROCESSES when using another family
# (qwen36, glm53, deepseek_v4, ...), comma-separated.
COLI_PROCESSES = [p.strip() for p in os.environ.get("COLI_PROCESSES", "qwen38").split(",") if p.strip()]

NONCE = str(int(time.time()))
MATH = MATH_TTFT = LONG = CODE = None
PARAMS = {}


def load_prompts(path):
    global MATH, MATH_TTFT, LONG, CODE, PARAMS
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    MATH = data["math"]
    MATH_TTFT = data["math_ttft"].replace("{nonce}", NONCE)
    LONG = (data["long_prefix"].replace("{nonce}", NONCE)
            + data["long_body"] * int(data["long_repeat"]))
    CODE = data["code"]
    PARAMS = data.get("params", {})


def post(url, payload, timeout=900, stream=False):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)


def stream_ttft(url, payload):
    """Return (ttft_s, n_chunks, wall_s, final_obj)."""
    start = time.perf_counter()
    first = None
    chunks = 0
    final = None
    with post(url, payload, stream=True) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line:
                continue
            if line.startswith("data:"):
                body = line[5:].strip()
                if body == "[DONE]":
                    break
                obj = json.loads(body)
                if obj.get("done") is not None or "eval_count" in obj:
                    final = obj
                delta = (obj.get("choices") or [{}])[0].get("delta", {}).get("content") if "choices" in obj else None
                if delta is None and "message" in obj:
                    delta = obj["message"].get("content")
                if delta:
                    if first is None:
                        first = time.perf_counter()
                    chunks += 1
            else:
                obj = json.loads(line)
                if obj.get("done"):
                    final = obj
                delta = obj.get("message", {}).get("content")
                if delta:
                    if first is None:
                        first = time.perf_counter()
                    chunks += 1
    wall = time.perf_counter() - start
    return (first - start if first else None), chunks, wall, final


def mem_gb(names):
    """Sum the working set (Windows) or RSS (POSIX) of the named processes, in GiB."""
    if os.name == "nt":
        ps = ("$s=0; " + " ".join(
            f"$s += (Get-Process -Name {n} -ErrorAction SilentlyContinue | Measure-Object WorkingSet64 -Sum).Sum;"
            for n in names) + " [math]::Round($s/1GB,2)")
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                             capture_output=True, text=True).stdout.strip()
        try:
            return float(out)
        except ValueError:
            return None
    try:
        out = subprocess.run(["ps", "-axo", "rss=,comm="], capture_output=True, text=True).stdout
        total = 0
        for line in out.splitlines():
            parts = line.strip().split(None, 1)
            if len(parts) != 2:
                continue
            if os.path.basename(parts[1].strip()) in names:
                total += int(parts[0])
        return round(total / 1024 / 1024, 2)
    except Exception:
        return None


def stop_process(proc):
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
    else:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


def wait_health(base, timeout=600):
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout:
        try:
            with urllib.request.urlopen(base + "/health", timeout=2) as r:
                if json.load(r).get("status") == "ok":
                    return time.perf_counter() - t0
        except Exception:
            pass
        time.sleep(0.5)
    raise TimeoutError("service did not become ready")


def run_inferssd(gguf, port, context):
    env = dict(os.environ)
    if RESOURCES:
        env["INFERSSD_RESOURCES"] = RESOURCES
    env["PATH"] = os.path.dirname(os.path.abspath(INFERSSD)) + os.pathsep + env.get("PATH", "")
    log = open(f"serve_{port}.log", "wb")
    proc = subprocess.Popen([INFERSSD, "serve", "-m", gguf, "--port", str(port),
                             "--context", str(context)], env=env, stdout=log, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{port}"
    try:
        load_s = wait_health(base)
        mem = mem_gb(["inferssd-server"])
        math2 = {"model": "local", "messages": [{"role": "user", "content": MATH}],
                 "temperature": 0, "max_tokens": 64, "stream": False}
        with post(base + "/v1/chat/completions", math2) as r:
            obj = json.load(r)
        tm = obj.get("timings", {})
        answer = obj["choices"][0]["message"]["content"].strip()
        math = {"model": "local", "messages": [{"role": "user", "content": MATH_TTFT}],
                "temperature": 0, "max_tokens": 64, "stream": True}
        ttft, chunks, wall, _ = stream_ttft(base + "/v1/chat/completions", math)
        # long prompt prefill
        lp = {"model": "local", "messages": [{"role": "user", "content": LONG}],
              "temperature": 0, "max_tokens": 8, "stream": False}
        with post(base + "/v1/chat/completions", lp) as r:
            lobj = json.load(r)
        lt = lobj.get("timings", {})
        # code
        cp = {"model": "local", "messages": [{"role": "user", "content": CODE}],
              "temperature": 0, "max_tokens": 128, "stream": False}
        with post(base + "/v1/chat/completions", cp) as r:
            cobj = json.load(r)
        ct = cobj.get("timings", {})
        return {
            "load_s": round(load_s, 2),
            "peak_mem_gb": mem,
            "math_answer": answer[:80].replace("\n", " "),
            "math_prompt_tokens": tm.get("prompt_n"),
            "math_prefill_tok_s": round(tm.get("prompt_per_second", 0), 2),
            "math_ttft_s": round(ttft, 3) if ttft else None,
            "math_decode_tok_s": round(tm.get("predicted_per_second", 0), 2),
            "long_prompt_tokens": lt.get("prompt_n"),
            "long_prefill_tok_s": round(lt.get("prompt_per_second", 0), 2),
            "code_decode_tok_s": round(ct.get("predicted_per_second", 0), 2),
            "code_answer": cobj["choices"][0]["message"]["content"].strip()[:80].replace("\n", " "),
        }
    finally:
        stop_process(proc)
        log.close()


def ollama_unload(model, port=11434):
    try:
        post(f"http://127.0.0.1:{port}/api/generate",
             {"model": model, "keep_alive": 0, "stream": False})
    except Exception:
        pass


def run_ollama(model, port, context):
    base = f"http://127.0.0.1:{port}"
    ollama_unload(model, port)
    time.sleep(1)
    math2 = {"model": model, "messages": [{"role": "user", "content": MATH}],
             "stream": False, "options": {"temperature": 0, "num_predict": 64, "num_ctx": context}}
    with post(base + "/api/chat", math2) as r:
        obj = json.load(r)
    answer = obj["message"]["content"].strip()
    load_s = obj.get("load_duration", 0) / 1e9
    mem = mem_gb(["ollama", "llama-server"])
    math = {"model": model, "messages": [{"role": "user", "content": MATH_TTFT}],
            "stream": True, "options": {"temperature": 0, "num_predict": 64, "num_ctx": context}}
    ttft, chunks, wall, final = stream_ttft(base + "/api/chat", math)
    lp = {"model": model, "messages": [{"role": "user", "content": LONG}],
          "stream": False, "options": {"temperature": 0, "num_predict": 8, "num_ctx": context}}
    with post(base + "/api/chat", lp) as r:
        lobj = json.load(r)
    cp = {"model": model, "messages": [{"role": "user", "content": CODE}],
          "stream": False, "options": {"temperature": 0, "num_predict": 128, "num_ctx": context}}
    with post(base + "/api/chat", cp) as r:
        cobj = json.load(r)
    def pps(o, key):
        n = o.get("eval_count" if key == "eval" else "prompt_eval_count", 0)
        d = o.get("eval_duration" if key == "eval" else "prompt_eval_duration", 0)
        return round(n / (d / 1e9), 2) if d else 0
    out = {
        "load_s": round(load_s, 2),
        "peak_mem_gb": mem,
        "math_answer": answer[:80].replace("\n", " "),
        "math_prompt_tokens": obj.get("prompt_eval_count"),
        "math_prefill_tok_s": pps(obj, "prompt"),
        "math_ttft_s": round(ttft, 3) if ttft else None,
        "math_decode_tok_s": pps(obj, "eval"),
        "long_prompt_tokens": lobj.get("prompt_eval_count"),
        "long_prefill_tok_s": pps(lobj, "prompt"),
        "code_decode_tok_s": pps(cobj, "eval"),
        "code_answer": cobj["message"]["content"].strip()[:80].replace("\n", " "),
    }
    ollama_unload(model, port)
    return out


def stream_colibri(url, payload):
    """Stream an OpenAI-style Colibri reply; return timing details measured on the client."""
    start = time.perf_counter()
    first = last = None
    chunks = 0
    text = ""
    usage = None
    with post(url, payload, stream=True) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            body = line[5:].strip()
            if body == "[DONE]":
                break
            obj = json.loads(body)
            if obj.get("usage"):
                usage = obj["usage"]
            choices = obj.get("choices") or []
            delta = choices[0].get("delta", {}).get("content") if choices else None
            if delta:
                now = time.perf_counter()
                if first is None:
                    first = now
                last = now
                chunks += 1
                text += delta
    return {"ttft": (first - start) if first else None, "first": first, "last": last,
            "wall": time.perf_counter() - start, "chunks": chunks, "text": text, "usage": usage or {}}


def run_colibri(model_dir, port, context):
    """Benchmark Colibri's OpenAI-compatible server on a model directory made by `coli import`."""
    if not COLI_HOME:
        raise SystemExit("COLI_HOME must point to the unpacked Colibri release directory (contains `coli`)")
    home = Path(COLI_HOME)
    log = open(f"serve_{port}.log", "wb")
    proc = subprocess.Popen([COLI_PYTHON, str(home / "coli"), "serve", "--model", model_dir,
                             "--port", str(port), "--ctx", str(context)],
                            cwd=str(home), stdout=log, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{port}"
    url = base + "/v1/chat/completions"
    model_id = f"colibri-{port}"
    try:
        load_s = wait_health(base)
        mem = mem_gb(COLI_PROCESSES)
        try:
            with urllib.request.urlopen(base + "/v1/models", timeout=5) as r:
                model_id = json.load(r)["data"][0]["id"]
        except Exception:
            pass

        def payload(content, max_tokens, stream):
            # enable_thinking=false matches the other engines' direct-answer setup; Colibri's
            # Qwen4 default would otherwise spend the whole token budget on reasoning_content.
            body = {"model": model_id, "messages": [{"role": "user", "content": content}],
                    "temperature": 0, "max_tokens": max_tokens, "stream": stream,
                    "enable_thinking": False}
            if stream:
                body["stream_options"] = {"include_usage": True}
            return body

        with post(url, payload(MATH, 64, False)) as r:
            obj = json.load(r)
        answer = obj["choices"][0]["message"]["content"].strip()
        mu = obj.get("usage", {})
        tt = stream_colibri(url, payload(MATH_TTFT, 64, True))
        lg = stream_colibri(url, payload(LONG, 8, True))
        cd = stream_colibri(url, payload(CODE, 128, True))

        def rate(res):
            """Decode tokens/s between the first and last streamed content chunk."""
            if not res["first"] or not res["last"] or res["last"] <= res["first"]:
                return None
            return round(max(res["usage"].get("completion_tokens", res["chunks"]) - 1, 1) / (res["last"] - res["first"]), 2)

        long_tokens = lg["usage"].get("prompt_tokens")
        return {
            "load_s": round(load_s, 2),
            "peak_mem_gb": mem,
            "math_answer": answer[:80].replace("\n", " "),
            "math_prompt_tokens": mu.get("prompt_tokens"),
            "math_prefill_tok_s": round(tt["usage"]["prompt_tokens"] / tt["ttft"], 2) if tt["ttft"] and tt["usage"].get("prompt_tokens") else None,
            "math_ttft_s": round(tt["ttft"], 3) if tt["ttft"] else None,
            "math_decode_tok_s": rate(tt),
            "long_prompt_tokens": long_tokens,
            "long_prefill_tok_s": round(long_tokens / lg["ttft"], 2) if long_tokens and lg["ttft"] else None,
            "code_decode_tok_s": rate(cd),
            "code_answer": cd["text"].strip()[:80].replace("\n", " "),
        }
    finally:
        stop_process(proc)
        log.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", choices=["inferssd", "ollama", "colibri"], required=True)
    ap.add_argument("--model", required=True, help="GGUF path for inferssd, model name for ollama")
    ap.add_argument("--label", required=True)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--context", type=int, default=4096)
    ap.add_argument("--prompts", default=str(BASE / "prompts.json"))
    ap.add_argument("--out", default=str(BASE / "results.csv"))
    args = ap.parse_args()
    load_prompts(args.prompts)
    if args.engine == "inferssd":
        row = run_inferssd(args.model, args.port, args.context)
    elif args.engine == "colibri":
        row = run_colibri(args.model, args.port, args.context)
    else:
        row = run_ollama(args.model, args.port, args.context)
    row = {"model": args.label, "engine": args.engine, **row}
    fields = ["model", "engine", "load_s", "peak_mem_gb", "math_prompt_tokens",
              "math_prefill_tok_s", "math_ttft_s", "math_decode_tok_s",
              "long_prompt_tokens", "long_prefill_tok_s", "code_decode_tok_s",
              "math_answer", "code_answer"]
    exists = os.path.exists(args.out)
    with open(args.out, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        if not exists:
            w.writeheader()
        w.writerow(row)
    print(json.dumps(row, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
