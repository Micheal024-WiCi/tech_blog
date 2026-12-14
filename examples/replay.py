# SPDX-License-Identifier: Apache-2.0
"""Send one fixed, public prompt to local InferSSD. Save only selected fields."""
import argparse
import json
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, ProxyHandler, build_opener


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--out", type=Path, default=Path("replay.json"))
    args = parser.parse_args()
    if args.out.exists():
        raise SystemExit("Output exists. Choose a new --out file.")
    base = f"http://127.0.0.1:{args.port}"
    opener = build_opener(ProxyHandler({}))

    def call(path, data=None):
        body = json.dumps(data).encode() if data is not None else None
        req = Request(base + path, data=body, headers={"Content-Type": "application/json"})
        try:
            with opener.open(req, timeout=180 if body else 8) as response:
                return json.load(response)
        except HTTPError as exc:
            raise SystemExit(f"{path}: HTTP {exc.code}") from None
        except (URLError, TimeoutError, ValueError):
            raise SystemExit(f"{path}: check port, service readiness and timeout") from None

    if call("/health").get("status") != "ok":
        raise SystemExit("Service not ready.")
    models = call("/v1/models").get("data", [])
    if len(models) != 1 or "Qwen4-35B-A3B-UD-Q4_K_M" not in models[0].get("id", ""):
        raise SystemExit("Expected one Qwen4-35B-A3B-UD-Q4_K_M model. Check /v1/models.")
    payload = {"model": models[0]["id"], "temperature": 0, "max_tokens": 64,
               "stream": False, "chat_template_kwargs": {"enable_thinking": False},
               "messages": [{"role": "user", "content": "只回答数字，2 加 3 等于几？"}]}
    start = time.perf_counter()
    result = call("/v1/chat/completions", payload)
    elapsed = round(time.perf_counter() - start, 3)
    answer = result["choices"][0]["message"].get("content")
    if not answer or not answer.strip():
        raise SystemExit("Empty final answer. Check model and token limit.")
    usage = result.get("usage") or {}
    record = {"request": payload, "answer": answer.strip(), "elapsed_s": elapsed,
              "usage": {k: usage.get(k) for k in ("prompt_tokens", "completion_tokens")}}
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, ensure_ascii=False, indent=2)
    print(f"Answer: {answer.strip()} | elapsed: {elapsed}s")


if __name__ == "__main__":
    main()
