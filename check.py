"""Local functional checks on trusted fixtures. Never called from the web service."""

import argparse
import hashlib
import json
import math
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(folder, *args):
    result = subprocess.run(args, cwd=folder, timeout=15, check=True,
                            capture_output=True, text=True)
    return result.stdout


def digital(source, folder):
    (folder / "design.v").write_bytes(source)
    run(folder, "iverilog", "-g2012", "-s", "bench", "-o", "sim",
        ROOT / "digital/testbench.v", "design.v")
    output = run(folder, "vvp", "sim")
    counts = re.findall(r"^PASS_COUNT=(\d+)$", output, re.M)
    if len(counts) != 1 or int(counts[0]) > 65536:
        raise ValueError("missing or invalid simulation result")
    passed = int(counts[0])
    return {"passed": passed, "vectors": 65536, "score": 10000 * passed // 65536}


def analog(source, folder):
    params = json.loads(source)
    if not isinstance(params, dict) or set(params) != {"r_ohm", "c_pf"}:
        raise ValueError("provide r_ohm and c_pf only")
    r, c = params["r_ohm"], params["c_pf"]
    if type(r) is not int or not 1000 <= r <= 100000 or type(c) is not int or not 10 <= c <= 1000:
        raise ValueError("expected 1–100 kΩ and 10–1000 pF in integer steps")
    # Only validated integers enter the fixed deck.
    (folder / "rc.cir").write_text(f"""Vibe Chip RC low pass
V1 in 0 AC 1
R1 in out {r}
C1 out 0 {c}p
.ac dec 250 100 100meg
.meas ac cutoff when vdb(out)=-3.01029995664 fall=1
.print ac vdb(out)
.end
""")
    log = run(folder, "ngspice", "-n", "-b", "rc.cir")
    found = re.search(r"(?im)^cutoff\s*=\s*([0-9.e+-]+)", log)
    if not found:
        raise ValueError("ngspice failed to measure cutoff")
    frequency = float(found[1])
    if not math.isfinite(frequency) or frequency <= 0:
        raise ValueError("invalid frequency")
    return {"cutoff_hz": frequency, "score": max(0, 10000 - round(abs(frequency - 100000) / 10))}


def evaluate(track, source):
    if not 0 < len(source) <= 65536:
        raise ValueError("invalid size")
    with tempfile.TemporaryDirectory() as tmp:
        result = {"digital": digital, "analog": analog}[track](source, Path(tmp))
    return {"digest": hashlib.sha256(source).hexdigest(), **result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("track", choices=["digital", "analog"])
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.track, args.source.read_bytes())))
