#!/usr/bin/env python3
"""Automated test suite for pybuild transpilation and cross-platform compilation."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List


TEST_CASES: Dict[str, str] = {
    "01_scalars_and_math.py": """#!/usr/bin/env python3
import math

def hyp(a: float, b: float) -> float:
    return math.sqrt(a * a + b * b)

def main() -> None:
    x: int = 10
    y: int = 3
    z: float = hyp(3.0, 4.0)
    ok: bool = (x // y == 3) and (x % y == 1)
    print(f"div={x // y}, mod={x % y}, hyp={z:.2f}, ok={ok}")

if __name__ == "__main__":
    main()
""",
    "02_lists_and_loops.py": """#!/usr/bin/env python3
def sum_ints(items: list[int]) -> int:
    total: int = 0
    for n in items:
        total += n
    return total

def main() -> None:
    nums: list[int] = [10, 20, 30]
    nums.append(40)
    nums[1] = 25
    popped: int = nums.pop()

    floats: list[float] = [1.5, 2.5]
    floats.append(3.0)

    has_25: bool = 25 in nums
    print(f"len={len(nums)}, popped={popped}, sum={sum_ints(nums)}, has25={has_25}, f_last={floats[-1]:.1f}")

if __name__ == "__main__":
    main()
""",
    "03_strings_and_strlist.py": """#!/usr/bin/env python3
def main() -> None:
    raw: str = "  Hello,World,Test  "
    clean: str = raw.strip()
    parts: list[str] = clean.split(",")
    joined: str = parts[0] + "-" + parts[2].lower()
    sub: str = clean[6:11]
    has_world: bool = "World" in clean
    eq_check: bool = (sub == "World") and (sub != "Other")
    idx: int = clean.find("World")
    replaced: str = clean.replace("World", "C17")
    print(f"joined={joined}, sub={sub}, has={has_world}, eq={eq_check}, idx={idx}, rep={replaced}")

if __name__ == "__main__":
    main()
""",
    "04_dicts_and_tuples.py": """#!/usr/bin/env python3
def bounds(nums: list[int]) -> tuple[int, int]:
    lo: int = nums[0]
    hi: int = nums[0]
    for n in nums:
        if n < lo:
            lo = n
        if n > hi:
            hi = n
    return (lo, hi)

def main() -> None:
    scores: dict[str, int] = {"alice": 10, "bob": 20}
    scores["charlie"] = 30
    scores["alice"] += 5

    meta: dict[str, str] = {"os": "linux", "lang": "c17"}
    missing: int = scores.get("dave", -1)
    lo, hi = bounds([9, 2, 17, 4])

    total_keys: int = 0
    for k in scores:
        total_keys += 1

    print(f"alice={scores['alice']}, missing={missing}, keys={total_keys}, lang={meta['lang']}, bounds={lo}..{hi}")

if __name__ == "__main__":
    main()
""",
    "05_cli_file_and_stdlib.py": """#!/usr/bin/env python3
import os
import random
import sys

def main() -> None:
    if len(sys.argv) < 2:
        print("Missing file path argument")
        sys.exit(1)

    target_file: str = sys.argv[1]
    with open(target_file, "w") as f:
        f.write("alpha\\n")
        f.write("beta\\n")

    exists_now: bool = os.path.isfile(target_file)
    line_count: int = 0
    with open(target_file, "r") as f:
        for line in f:
            if len(line.strip()) > 0:
                line_count += 1

    random.seed(42)
    r: int = random.randint(1, 10)
    print(f"exists={exists_now}, lines={line_count}, rand_ok={1 <= r <= 10}, arg0_len={len(sys.argv[0]) > 0}")

if __name__ == "__main__":
    main()
""",
}

EXPECTED_OUTPUTS: Dict[str, str] = {
    "01_scalars_and_math.py": "div=3, mod=1, hyp=5.00, ok=True",
    "02_lists_and_loops.py": "len=3, popped=40, sum=65, has25=True, f_last=3.0",
    "03_strings_and_strlist.py": "joined=Hello-test, sub=World, has=True, eq=True, idx=6, rep=Hello,C17,Test",
    "04_dicts_and_tuples.py": "alice=15, missing=-1, keys=3, lang=c17, bounds=2..17",
    "05_cli_file_and_stdlib.py": "exists=True, lines=2, rand_ok=True, arg0_len=True",
}


def find_pybuild() -> Path:
    local_candidate = Path("./pybuild").resolve()
    if local_candidate.is_file():
        return local_candidate
    which_candidate = shutil.which("pybuild")
    if which_candidate:
        return Path(which_candidate).resolve()
    raise FileNotFoundError("Could not find ./pybuild in current directory or on PATH.")


def verify_cross_targets(release_dir: Path, stem: str) -> List[str]:
    expected_artifacts = {
        "linux": release_dir / "linux" / stem,
        "arm64": release_dir / "arm64" / stem,
        "windows": release_dir / "windows" / f"{stem}.exe",
        "macos": release_dir / "macos" / stem,
    }
    missing: List[str] = []
    for os_name, path in expected_artifacts.items():
        if not path.is_file() or path.stat().st_size == 0:
            missing.append(f"{os_name} ({path})")
    pdb_path = release_dir / "windows" / f"{stem}.pdb"
    if pdb_path.exists():
        missing.append(f"unexpected .pdb symbol file ({pdb_path})")
    return missing


def run_suite() -> int:
    pybuild_bin = find_pybuild()
    has_zig = shutil.which("zig") is not None
    build_target = "all" if has_zig else "linux"

    print(f"Using pybuild : {pybuild_bin}")
    print(f"Build target  : {build_target} (zig {'found' if has_zig else 'not found'})")
    print("-" * 60)

    failures = 0
    with tempfile.TemporaryDirectory(prefix="pybuild_test_") as tmp:
        work_dir = Path(tmp)
        release_dir = work_dir / "release"

        for filename, code in TEST_CASES.items():
            src_path = work_dir / filename
            src_path.write_text(code, encoding="utf-8")
            stem = src_path.stem

            # 1. Run pybuild to transpile and compile
            build_cmd = [
                sys.executable,
                str(pybuild_bin),
                str(src_path),
                "-t",
                build_target,
                "-r",
                str(release_dir),
            ]
            build_proc = subprocess.run(build_cmd, capture_output=True, text=True)
            if build_proc.returncode != 0:
                print(f"[FAIL] {filename}: compilation failed")
                print(build_proc.stderr.strip())
                failures += 1
                continue

            # 2. Check cross-compiled artifacts if zig is installed
            if has_zig:
                missing = verify_cross_targets(release_dir, stem)
                if missing:
                    print(f"[FAIL] {filename}: artifact check failed -> {', '.join(missing)}")
                    failures += 1
                    continue

            # 3. Execute native Linux binary and compare stdout against Python reference
            linux_bin = release_dir / "linux" / stem
            run_args: List[str] = []
            if filename == "05_cli_file_and_stdlib.py":
                run_args.append(str(work_dir / "io_scratch.txt"))

            exec_proc = subprocess.run(
                [str(linux_bin), *run_args],
                capture_output=True,
                text=True,
                timeout=10,
            )
            actual_out = exec_proc.stdout.strip()
            expected_out = EXPECTED_OUTPUTS[filename]

            if exec_proc.returncode != 0 or actual_out != expected_out:
                print(f"[FAIL] {filename}: runtime output mismatch")
                print(f"  Expected : {expected_out!r}")
                print(f"  Actual   : {actual_out!r} (exit={exec_proc.returncode})")
                if exec_proc.stderr:
                    print(f"  Stderr   : {exec_proc.stderr.strip()}")
                failures += 1
                continue

            print(f"[PASS] {filename} -> {actual_out}")

    print("-" * 60)
    total = len(TEST_CASES)
    passed = total - failures
    print(f"Summary: {passed}/{total} test suites passed.")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(run_suite())
