# kmap-solver

Minimise a Boolean function from its minterms, draw the Karnaugh map with the chosen groups, and check the answer against the truth table.

The minimisation is Quine-McCluskey for the prime implicants, then an exact search for the smallest cover. Ties are broken by the number of literals, so a two-literal term wins over a three-literal one even when both cover the function.

## What it does

- Takes 2, 3 or 4 variables, a list of minterms, and an optional list of don't-cares.
- Prints the minimal sum of products, the prime implicant pattern behind each term, and the minterms each term covers.
- Writes a PNG of the map: 1s, 0s and X cells, Gray-code axis labels, the minterm number in each cell, and every chosen group outlined (a group that runs off one edge is drawn on the opposite edge too).
- Verifies the result: it evaluates the minimised expression on all 2^n input combinations and fails loudly if any minterm is 0 or any maxterm is 1.

## How to run

```bash
pip install -r requirements.txt
python kmap_solver.py --vars 4 --minterms 0,1,2,5,6,7,8,9,10,14 --dont-cares 3,11 --png example_map.png
python test_kmap_solver.py
```

Options: `--vars` (2 to 4), `--minterms`, `--dont-cares`, `--png`, `--json`.

## Example output

This is the real output of the command above:

```
Variables: 4
Minterms: [0, 1, 2, 5, 6, 7, 8, 9, 10, 14]
Don't-cares: [3, 11]

Minimal SOP: F = CD' + B' + A'D
Terms: 3, literals: 5
    --10  ->  CD'        covers [2, 6, 10, 14]
    -0--  ->  B'         covers [0, 1, 2, 3, 8, 9, 10, 11]
    0--1  ->  A'D        covers [1, 3, 5, 7]

Verified: matches the truth table on all 16 input combinations.
Map written to example_map.png
```

Note the middle term: `B'` covers 3 and 11, both don't-cares, and it is what lets the expression drop from four terms to three.

The four corners of a 4-variable map are one group, because the map wraps in both directions:

```
$ python kmap_solver.py --vars 4 --minterms 0,2,8,10
Minimal SOP: F = B'D'
Terms: 1, literals: 2
    -0-0  ->  B'D'       covers [0, 2, 8, 10]

Verified: matches the truth table on all 16 input combinations.
```

## What the test checks

`test_kmap_solver.py` runs:

- Known answers: the four corners give `B'D'`, all eight minterms of three variables give `1`, `{1,3}` gives `A'C`, and `{0,2}` with don't-cares `{1,3}` gives `A'`.
- 150 random functions on 3 and 4 variables: every one must verify against its own truth table.
- 40 random 3-variable functions compared against a brute-force search over every subset of prime implicants: the term count must equal the true minimum.
- Bad input is rejected: a minterm outside the variable count, the same index as both minterm and don't-care, negative numbers.
- The map is drawn for 2, 3 and 4 variables and the PNG is written.

## Limits

- Up to 4 variables, which is what a hand-drawn map holds. More variables would need a different minimiser (the exact cover search is exponential).
- The output is minimal SOP only. POS is not implemented.
- `E` appears in the variable list but 5-variable maps are not drawn.
