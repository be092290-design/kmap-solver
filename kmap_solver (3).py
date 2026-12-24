"""Karnaugh map minimiser.

Minimises a Boolean function given as minterms (and optional don't-cares),
using Quine-McCluskey for the prime implicants and an exact cover search for
the smallest sum of products. Draws the K-map with the chosen groups and
checks the result against the truth table.

Example:
    python kmap_solver.py --vars 4 --minterms 0,2,8,10 --png kmap.png
"""

import argparse
import itertools
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

VARS = ["A", "B", "C", "D", "E"]
# Gray-code order used along both axes of the map.
GRAY = {
    1: ["0", "1"],
    2: ["00", "01", "11", "10"],
    3: ["000", "001", "011", "010", "110", "111", "101", "100"],
}


# --------------------------------------------------------------------------
# Quine-McCluskey
# --------------------------------------------------------------------------
def _ones(pattern):
    return pattern.count("1")


def _combine(first, second):
    """Return the pattern with the single differing bit replaced by '-', or None."""
    difference = 0
    position = -1
    for index, (a, b) in enumerate(zip(first, second)):
        if a != b:
            difference += 1
            position = index
            if difference > 1:
                return None
    if difference != 1:
        return None
    return first[:position] + "-" + first[position + 1:]


def prime_implicants(nvars, minterms, dont_cares):
    """Return {pattern: set of covered minterms} for every prime implicant."""
    terms = sorted(minterms | dont_cares)
    current = {}
    for term in terms:
        pattern = format(term, f"0{nvars}b")
        current.setdefault(pattern, set()).add(term)

    primes = {}
    while current:
        patterns = sorted(current)
        combined = {}
        used = set()
        for i, first in enumerate(patterns):
            for second in patterns[i + 1:]:
                if _ones(second) - _ones(first) > 1:
                    continue
                merged = _combine(first, second)
                if merged is None:
                    continue
                used.add(first)
                used.add(second)
                combined.setdefault(merged, set()).update(
                    current[first] | current[second]
                )
        for pattern in patterns:
            if pattern not in used:
                primes[pattern] = current[pattern]
        current = combined
    return primes


def _covers(primes, chosen, minterms):
    covered = set()
    for pattern in chosen:
        covered |= primes[pattern]
    return minterms <= covered


def minimal_cover(nvars, minterms, dont_cares):
    """Choose the fewest prime implicants that cover every minterm.

    Ties are broken by the number of literals, then by the expression text.
    """
    if not minterms:
        return []
    primes = prime_implicants(nvars, minterms, dont_cares)
    patterns = sorted(primes)

    best = None
    for size in range(1, len(patterns) + 1):
        for combination in itertools.combinations(patterns, size):
            if not _covers(primes, combination, minterms):
                continue
            literals = sum(nvars - pattern.count("-") for pattern in combination)
            key = (literals, sorted(combination))
            if best is None or key < best[0]:
                best = (key, list(combination))
        if best is not None:
            return best[1]
    raise RuntimeError("no cover found")


def pattern_to_term(pattern):
    literals = []
    for variable, bit in zip(VARS, pattern):
        if bit == "1":
            literals.append(variable)
        elif bit == "0":
            literals.append(variable + "'")
    return "".join(literals) if literals else "1"


def expression(terms):
    return " + ".join(terms) if terms else "0"


def evaluate(pattern, assignment):
    """True when the assignment matches the pattern."""
    for bit, value in zip(pattern, assignment):
        if bit == "-":
            continue
        if bit != value:
            return False
    return True


def truth_table_check(nvars, patterns, minterms, dont_cares):
    """Compare the minimised function with the given truth table."""
    mismatches = []
    for value in range(2 ** nvars):
        assignment = format(value, f"0{nvars}b")
        result = any(evaluate(pattern, assignment) for pattern in patterns)
        if value in minterms and not result:
            mismatches.append((value, "should be 1"))
        elif value not in minterms and value not in dont_cares and result:
            mismatches.append((value, "should be 0"))
    return mismatches


# --------------------------------------------------------------------------
# Drawing
# --------------------------------------------------------------------------
def _axis_bits(nvars):
    """Return (row labels, column labels) for the map."""
    if nvars == 2:
        return ["0", "1"], ["0", "1"]
    if nvars == 3:
        return ["0", "1"], GRAY[2]
    return GRAY[2], GRAY[2]


def _torus_segments(indices, size):
    """Split a circular contiguous set of indices into (start, end) pieces.

    A group that runs off one edge of the map comes back on the opposite edge,
    so it is drawn as two pieces, one at each edge.
    """
    ordered = sorted(indices)
    if not ordered:
        return []
    if len(ordered) == size:
        return [(0, size - 1)]
    runs = []
    start = previous = ordered[0]
    for index in ordered[1:]:
        if index == previous + 1:
            previous = index
            continue
        runs.append((start, previous))
        start = previous = index
    runs.append((start, previous))
    if len(runs) > 1 and runs[0][0] == 0 and runs[-1][1] == size - 1:
        return [runs[-1]] + runs[1:-1] + [runs[0]]
    return runs


def draw_map(nvars, minterms, dont_cares, patterns, path, title=None):
    """Draw the K-map and outline every chosen group."""
    row_labels, column_labels = _axis_bits(nvars)
    row_count, column_count = len(row_labels), len(column_labels)
    column_bits = len(column_labels[0])
    row_bits = nvars - column_bits

    figure, axis = plt.subplots(
        figsize=(2.4 + 1.15 * column_count, 2.2 + 0.95 * row_count)
    )
    axis.set_xlim(0, column_count)
    axis.set_ylim(0, row_count)
    axis.axis("off")

    def row_y(row_index):
        """Y of the bottom edge of a row, with row 0 at the top of the map."""
        return row_count - 1 - row_index

    for row_index, row_label in enumerate(row_labels):
        for column_index, column_label in enumerate(column_labels):
            value = int(row_label + column_label, 2)
            if value in minterms:
                fill, text = "#dceefb", "1"
            elif value in dont_cares:
                fill, text = "#f4e7c5", "X"
            else:
                fill, text = "#ffffff", "0"
            bottom = row_y(row_index)
            axis.add_patch(Rectangle((column_index, bottom), 1, 1,
                                     facecolor=fill, edgecolor="#3b3b3b",
                                     linewidth=1.2))
            axis.text(column_index + 0.5, bottom + 0.47, text, ha="center",
                      va="center", fontsize=14)
            axis.text(column_index + 0.09, bottom + 0.9, str(value), ha="left",
                      va="top", fontsize=7, color="#8a8a8a")

    colours = ["#e4572e", "#17bebb", "#6a4c93", "#5f8d4e", "#f4a259", "#2e86ab"]
    row_position = {label: index for index, label in enumerate(row_labels)}
    column_position = {label: index for index, label in enumerate(column_labels)}
    for number, pattern in enumerate(patterns):
        covered = [value for value in range(2 ** nvars)
                   if evaluate(pattern, format(value, f"0{nvars}b"))]
        row_indices = set()
        column_indices = set()
        for value in covered:
            bits = format(value, f"0{nvars}b")
            row_indices.add(row_position[bits[:row_bits]])
            column_indices.add(column_position[bits[row_bits:]])
        colour = colours[number % len(colours)]
        for row_start, row_end in _torus_segments(row_indices, row_count):
            for column_start, column_end in _torus_segments(column_indices, column_count):
                bottom = row_y(row_end)
                height = (row_end - row_start + 1)
                axis.add_patch(Rectangle(
                    (column_start + 0.07, bottom + 0.07),
                    (column_end - column_start + 1) - 0.14,
                    height - 0.14,
                    fill=False, edgecolor=colour, linewidth=2.8,
                    joinstyle="round", zorder=5))

    for row_index, label in enumerate(row_labels):
        axis.text(-0.12, row_y(row_index) + 0.5, label, ha="right",
                  va="center", fontsize=11)
    for column_index, label in enumerate(column_labels):
        axis.text(column_index + 0.5, row_count + 0.12, label, ha="center",
                  va="bottom", fontsize=11)
    axis.text(-0.55, row_count - 0.5, "/".join(VARS[:row_bits]), ha="right",
              va="center", fontsize=11, fontweight="bold")
    axis.text(column_count / 2, row_count + 0.62,
              "/".join(VARS[row_bits:row_bits + column_bits]),
              ha="center", va="bottom", fontsize=11, fontweight="bold")
    axis.set_title(title or "K-map with the chosen groups", fontsize=11,
                   pad=34)
    figure.tight_layout()
    figure.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(figure)


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------
def parse_terms(text):
    if text is None or text.strip() == "":
        return set()
    return {int(part) for part in text.replace(" ", "").split(",") if part != ""}


def solve(nvars, minterms, dont_cares):
    overlap = minterms & dont_cares
    if overlap:
        raise ValueError(f"these values are both minterm and don't-care: {sorted(overlap)}")
    highest = 2 ** nvars - 1
    for value in minterms | dont_cares:
        if value < 0 or value > highest:
            raise ValueError(f"{value} does not fit in {nvars} variables (0..{highest})")

    patterns = minimal_cover(nvars, minterms, dont_cares)
    terms = [pattern_to_term(pattern) for pattern in patterns]
    mismatches = truth_table_check(nvars, patterns, minterms, dont_cares)
    return {
        "variables": nvars,
        "minterms": sorted(minterms),
        "dont_cares": sorted(dont_cares),
        "implicants": patterns,
        "terms": terms,
        "expression": expression(terms),
        "term_count": len(terms),
        "literal_count": sum(nvars - pattern.count("-") for pattern in patterns),
        "verified": not mismatches,
        "mismatches": mismatches,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Minimise a Boolean function with a Karnaugh map.")
    parser.add_argument("--vars", type=int, default=4, help="number of variables (2, 3 or 4)")
    parser.add_argument("--minterms", default="", help="comma separated minterms, e.g. 0,2,8,10")
    parser.add_argument("--dont-cares", default="", help="comma separated don't-cares")
    parser.add_argument("--png", default="", help="write the drawn map to this PNG file")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args(argv)

    if args.vars not in (2, 3, 4):
        parser.error("--vars must be 2, 3 or 4")

    result = solve(args.vars, parse_terms(args.minterms), parse_terms(args.dont_cares))

    if args.png:
        draw_map(args.vars, parse_terms(args.minterms), parse_terms(args.dont_cares),
                  result["implicants"], args.png,
                  title=f"F = {result['expression']}")

    if args.json:
        print(json.dumps(result, indent=2))
        return 0 if result["verified"] else 1

    print(f"Variables: {result['variables']}")
    print(f"Minterms: {result['minterms']}")
    print(f"Don't-cares: {result['dont_cares']}")
    print()
    print(f"Minimal SOP: F = {result['expression']}")
    print(f"Terms: {result['term_count']}, literals: {result['literal_count']}")
    for pattern, term in zip(result["implicants"], result["terms"]):
        covered = sorted(value for value in range(2 ** result["variables"])
                         if evaluate(pattern, format(value, f"0{result['variables']}b")))
        print(f"  {pattern:>6}  ->  {term:<10} covers {covered}")
    print()
    if result["verified"]:
        total = 2 ** result["variables"]
        print(f"Verified: matches the truth table on all {total} input combinations.")
    else:
        print("NOT verified, mismatches:", result["mismatches"])
    if args.png:
        print(f"Map written to {args.png}")
    return 0 if result["verified"] else 1


if __name__ == "__main__":
    sys.exit(main())
