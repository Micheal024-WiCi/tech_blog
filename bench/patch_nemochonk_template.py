# SPDX-License-Identifier: Apache-2.0
"""Patch the NemoChonk (Mistral 5 Nano) chat template inside a GGUF, in place, without changing its length.

Why: the unsloth NemoChonk GGUF embeds a Mistral v15 chat template that uses the negative
literal `-1` as a sentinel (`namespace(idx=-1)`, `strip_idx=-1`, `else -1`). The Jinja parser
bundled with InferSSD 261222.730 rejects the unary minus:

    common_chat_templates_init: error: Unexpected token: - of type 21
    srv init: init: chat template parsing error: ...

`inferssd serve` has no --no-jinja / --chat-template flag, so this script rewrites the four
`-1` sentinels to the equivalent `(0-1)` and pads the leading Jinja comment so the string
keeps its exact byte length (every GGUF tensor offset stays valid). The original template is
saved next to the GGUF as `<gguf>.chat_template.jinja`; `--revert` restores it byte for byte.

Usage:
  python patch_nemochonk_template.py <model.gguf>
  python patch_nemochonk_template.py <model.gguf> --revert
"""
import argparse, struct, sys
from pathlib import Path

REPS = [(b"namespace(idx=-1)", b"namespace(idx=(0-1))"),
        (b"strip_idx=-1)", b"strip_idx=(0-1))"),
        (b"else -1 -%}", b"else (0-1) -%}"),
        (b" (tokenizer v15)", b"")]
SIZES = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}


def find_template(f):
    """Return (offset, bytes) of tokenizer.chat_template in an open GGUF file."""
    f.seek(0)
    if f.read(4) != b"GGUF":
        raise SystemExit("not a GGUF file")
    f.read(4)
    _, nkv = struct.unpack("<QQ", f.read(16))

    def rstr():
        n, = struct.unpack("<Q", f.read(8)); return f.read(n)

    for _ in range(nkv):
        k = rstr().decode("utf-8", "replace")
        vt, = struct.unpack("<I", f.read(4))
        if vt == 8:
            v = rstr()
            if k == "tokenizer.chat_template":
                return f.tell() - len(v), v
        elif vt in SIZES:
            f.read(SIZES[vt])
        elif vt == 9:
            et, n = struct.unpack("<IQ", f.read(12))
            if et == 8:
                for _ in range(n):
                    rstr()
            elif et in SIZES:
                f.seek(SIZES[et] * n, 1)
            else:
                raise SystemExit(f"unknown array element type {et}")
        else:
            raise SystemExit(f"unknown GGUF value type {vt} for key {k}")
    raise SystemExit("tokenizer.chat_template not found")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("gguf", type=Path)
    ap.add_argument("--revert", action="store_true", help="restore the original template saved as <gguf>.chat_template.jinja")
    a = ap.parse_args()
    sidecar = Path(str(a.gguf) + ".chat_template.jinja")
    with open(a.gguf, "r+b") as f:
        off, old = find_template(f)
        if a.revert:
            orig = sidecar.read_bytes().replace(b"\r\n", b"\n")
            if len(orig) != len(old):
                raise SystemExit(f"sidecar length {len(orig)} != template length {len(old)}")
            f.seek(off); f.write(orig); f.flush()
            print(f"reverted {len(orig)} bytes at offset {off}")
            return
        new = old
        for src, dst in REPS:
            print(f"{src!r} -> {dst!r} x{new.count(src)}")
            new = new.replace(src, dst)
        pad = len(old) - len(new)
        if pad > 0 and new.startswith(b"{#-"):
            new = new[:3] + b" " * pad + new[3:]   # pad inside the leading Jinja comment
        if new == old:
            print("already patched (nothing to do)")
            return
        if len(new) != len(old):
            raise SystemExit(f"length changed: {len(old)} -> {len(new)}; refusing to write")
        if not sidecar.exists():
            sidecar.write_bytes(old)
            print(f"saved original template to {sidecar}")
        f.seek(off); f.write(new); f.flush()
        print(f"patched {len(new)} bytes at offset {off}")


if __name__ == "__main__":
    main()
