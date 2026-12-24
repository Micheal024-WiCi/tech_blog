# SPDX-License-Identifier: Apache-2.0
"""Write machine.json with the hardware and software baseline used for a run."""
import argparse, json, os, platform, shutil, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
from bench import INFERSSD, OLLAMA  # noqa: E402  (resolved from env / PATH / known paths)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def ps(cmd):
    if os.name != "nt":
        return ""
    cmd = "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); " + cmd
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout.strip()


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        out = (r.stdout or r.stderr).strip()
        return out.splitlines()[0] if out else ""
    except Exception as exc:
        return f"error: {exc}"


def first_line(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return (r.stdout or "").strip().splitlines()[0].strip()
    except Exception:
        return ""


def non_windows_meta():
    sysname = platform.system()
    if sysname == "Linux":
        cpu = next((l.split(":", 1)[1].strip() for l in Path("/proc/cpuinfo").read_text().splitlines()
                    if l.startswith("model name")), platform.processor())
        mem_kb = next((int(l.split()[1]) for l in Path("/proc/meminfo").read_text().splitlines()
                       if l.startswith("MemTotal")), 0)
        ram = round(mem_kb / 1024 / 1024, 1)
        disks = "; ".join(f"{p} free {round(shutil.disk_usage(p).free / 1024**3, 1)} GiB"
                          for p in ("/", str(Path.home())))
    elif sysname == "Darwin":
        cpu = first_line(["sysctl", "-n", "machdep.cpu.brand_string"])
        ram = round(int(first_line(["sysctl", "-n", "hw.memsize"]) or 0) / 1024**3, 1)
        disks = f"/ free {round(shutil.disk_usage('/').free / 1024**3, 1)} GiB"
    else:
        cpu, ram, disks = platform.processor(), None, ""
    return cpu, ram, disks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(BASE / "machine.json"))
    args = ap.parse_args()

    if os.name == "nt":
        cpu = ps("(Get-CimInstance Win32_Processor | Select-Object -First 1).Name")
        ram_raw = ps("(Get-CimInstance Win32_OperatingSystem).TotalVisibleMemorySize")
        ram = round(int(ram_raw) / 1024 / 1024, 1) if ram_raw.isdigit() else None
        gpu = ps("Get-CimInstance Win32_VideoController | ForEach-Object { $_.Name + ' | driver ' + $_.DriverVersion }")
        disks = ps("Get-PSDrive -PSProvider FileSystem | ForEach-Object { $_.Name + ' free ' + [math]::Round($_.Free/1GB,1) + ' GiB' }")
        caption = ps("(Get-CimInstance Win32_OperatingSystem).Caption")
    else:
        cpu, ram, disks = non_windows_meta()
        gpu, caption = "", ""

    nvidia_smi = ps("nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader 2>&1") \
        if os.name == "nt" else (run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total",
                                      "--format=csv,noheader"]) or "nvidia-smi not found")
    notes = [
        "Runs are sequential; each engine is unloaded/stopped before the next measurement.",
        "InferSSD peak_mem_gb is the server process working set after load (mmap-backed weights may be under-counted); Ollama sums ollama + llama-server."
        if os.name == "nt" else
        "peak_mem_gb is the summed RSS of the engine processes (mmap-backed pages may be under-counted).",
    ]
    if "Fail" in nvidia_smi or "error" in nvidia_smi.lower():
        notes.insert(0, "nvidia-smi failed, so GPU acceleration is unconfirmed; treat results as CPU/fallback-path numbers.")

    meta = {
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "os": platform.platform(),
        "windows_caption": caption,
        "cpu": cpu,
        "cores": os.cpu_count(),
        "ram_gib": ram,
        "gpu": gpu,
        "nvidia_smi": nvidia_smi,
        "disks": disks,
        "infer_ssd_exe": os.path.basename(INFERSSD),
        "infer_ssd_version": run([INFERSSD, "--version"]),
        "ollama_version": run([OLLAMA, "--version"]),
        "python": sys.version.split()[0],
        "notes": notes,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
