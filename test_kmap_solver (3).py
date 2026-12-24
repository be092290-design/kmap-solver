"""Self-check for kmap_solver. Run: python test_kmap_solver.py"""

import itertools
import os
import random
import tempfile

import kmap_solver as solver

failures = []


def check(name, condition, detail=""):
    if condition:
        print(f"ok   {name}")
    else:
        print(f"FAIL {name} {detail}")
        failures.append(name)


def test_known_expressions():
    cases = [
        (4, {0, 2, 8, 10}, set(), "B'D'"),
        (3, {0, 1, 2, 3, 4, 5, 6, 7}, set(), "1"),
        (3, {1, 3}, set(), "A'C"),
        (3, {0, 2}, {1, 3}, "A'"),
        (2, {0, 3}, set(), "A'B' + AB"),
        (4, {5}, set(), "A'BC'D"),
    ]
    for nvars, minterms, dont_cares, expected in cases:
        result = solver.solve(nvars, minterms, dont_cares)
        check(f"{nvars} vars {sorted(minterms)} dc {sorted(dont_cares)}",
              result["expression"] == expected,
              f"got {result['expression']!r} want {expected!r}")
        check(f"  verified {sorted(minterms)}", result["verified"], str(result["mismatches"]))


def test_dont_care_not_used_when_useless():
    result = solver.solve(4, {0}, {15})
    check("single minterm stays single", result["expression"] == "A'B'C'D'",
          result["expression"])
    check("don't-care 15 is not covered", result["term_count"] == 1)


def test_every_function_is_verified():
    random.seed(7)
    bad = 0
    for _ in range(150):
        nvars = random.choice([3, 4])
        values = list(range(2 ** nvars))
        minterms = {value for value in values if random.random() < 0.5}
        dont_cares = {value for value in values if random.random() < 0.15} - minterms
        if not minterms:
            continue
        result = solver.solve(nvars, minterms, dont_cares)
        if not result["verified"]:
            bad += 1
    check("150 random functions all verified", bad == 0, f"{bad} mismatched")


def test_optimality_against_brute_force():
    random.seed(11)
    wrong = 0
    for _ in range(40):
        minterms = {value for value in range(8) if random.random() < 0.5}
        if not minterms:
            continue
        primes = solver.prime_implicants(3, minterms, set())
        patterns = list(primes)
        best_size = None
        for size in range(1, len(patterns) + 1):
            for combination in itertools.combinations(patterns, size):
                covered = set()
                for pattern in combination:
                    covered |= primes[pattern]
                if minterms <= covered:
                    best_size = size
                    break
            if best_size is not None:
                break
        result = solver.solve(3, minterms, set())
        if result["term_count"] != best_size:
            wrong += 1
    check("term count matches brute force minimum", wrong == 0, f"{wrong} cases off")


def test_rejects_bad_input():
    for nvars, minterms, dont_cares in [(3, {8}, set()), (3, {1}, {1}), (2, {-1}, set())]:
        try:
            solver.solve(nvars, minterms, dont_cares)
        except ValueError:
            print(f"ok   rejected {nvars} vars {sorted(minterms)} dc {sorted(dont_cares)}")
        else:
            print(f"FAIL rejected {nvars} vars {sorted(minterms)}")
            failures.append("bad input")


def test_map_drawing():
    for nvars, minterms, dont_cares in [(2, {0, 1}, set()), (3, {0, 2, 4, 6}, set()),
                                        (4, {0, 2, 8, 10}, set()),
                                        (4, {0, 1, 2, 5, 6, 7, 8, 9, 10, 14}, {3, 11})]:
        result = solver.solve(nvars, minterms, dont_cares)
        path = os.path.join(tempfile.gettempdir(), f"kmap_test_{nvars}_{len(minterms)}.png")
        solver.draw_map(nvars, minterms, dont_cares, result["implicants"], path)
        check(f"map drawn {nvars} vars", os.path.getsize(path) > 3000)


if __name__ == "__main__":
    test_known_expressions()
    test_dont_care_not_used_when_useless()
    test_every_function_is_verified()
    test_optimality_against_brute_force()
    test_rejects_bad_input()
    test_map_drawing()
    print()
    if failures:
        print(f"{len(failures)} check(s) failed")
        raise SystemExit(1)
    print("all checks passed")
