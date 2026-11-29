#!/usr/bin/env python3
import math
import sys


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
    scores: dict[str, int] = {"alice": 92, "bob": 85}
    scores["charlie"] = 97

    lo, hi = bounds([14, 3, 29, 8])
    hyp: float = math.sqrt(3.0 * 3.0 + 4.0 * 4.0)
    print(f"Charlie={scores['charlie']}, Bounds=({lo}, {hi}), Hyp={hyp:.1f}, Args={len(sys.argv)}")


if __name__ == "__main__":
    main()
