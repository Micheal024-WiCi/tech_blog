# SPDX-License-Identifier: Apache-2.0
"""Summarize the tutorial's paired A/B timing sheet. Standard library only."""
import csv
import math
import sys
from pathlib import Path
from statistics import median

FIELDS = ("load_s", "ttft_s", "prefill_tok_s", "last128_tok_s", "wall_s", "prefill_read_mib")


def summarize(path):
    groups = {"A": [], "B": []}
    settings = {}
    seen = set()
    prompts = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for line, row in enumerate(csv.DictReader(stream), 2):
            group = row.pop("group")
            run = int(row.pop("run"))
            key = (group, run)
            if group not in groups or key in seen or run < 1:
                raise ValueError(f"line {line}: invalid group or duplicate run")
            seen.add(key)
            x = {k: float(v) for k, v in row.items()}
            if not all(math.isfinite(v) and v >= 0 for v in x.values()):
                raise ValueError(f"line {line}: invalid value")
            if not (x["output_tokens"] == 256 and x["prompt_tokens"] > 0 and
                    x["prefill_s"] > 0 and 0 < x["t128_s"] < x["t256_s"] and
                    0 < x["ttft_s"] <= x["wall_s"] and x["wall_s"] >= x["t256_s"]):
                raise ValueError(f"line {line}: invalid timing window or token count")
            config = (x["host_mib"], x["slots"])
            if settings.setdefault(group, config) != config:
                raise ValueError(f"line {line}: settings changed within group")
            prompts.add(x["prompt_tokens"])
            x["prefill_tok_s"] = x["prompt_tokens"] / x["prefill_s"]
            x["last128_tok_s"] = 128 / (x["t256_s"] - x["t128_s"])
            groups[group].append((run, x))
    if len(prompts) != 1 or min(map(len, groups.values())) < 3:
        raise ValueError("need identical prompt length and >=3 runs per group")
    if {k for g, k in seen if g == "A"} != {k for g, k in seen if g == "B"}:
        raise ValueError("unpaired runs")
    if any(b <= a for a, b in zip(settings["A"], settings["B"])):
        raise ValueError("expected higher effective host budget and more slots in B")
    for group, records in groups.items():
        print(group, "host_mib, slots:", settings[group])
        for run, x in records:
            print(f"  {run}: prefill={x['prefill_tok_s']:.2f} last128={x['last128_tok_s']:.2f}")
        for field in FIELDS:
            values = [x[field] for _, x in records]
            print(f"  {field}: {median(values):.2f} [{min(values):.2f}, {max(values):.2f}]")


if __name__ == "__main__":
    try:
        summarize(Path(sys.argv[1]))
    except (IndexError, KeyError, OSError, ValueError, TypeError) as error:
        raise SystemExit(f"Check input: python summarize.py timing-example.csv ({error})") from None
