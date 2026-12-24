from collections.abc import Callable, Mapping, Sequence
from itertools import combinations, product
from random import Random
from typing import Any

# Number of candidates compared to cover each remaining pair of values
NB_CANDIDATES = 50


def pairwise(parameters: Mapping[str, Sequence[Any]], is_valid: Callable[[dict[str, Any]], bool]) -> list[dict[str, Any]]:
    """Return valid combinations covering every pair of values that a valid combination can hold.

    The result only depends on the arguments, as required by pytest-xdist.
    """
    names = list(parameters)
    # Combinations are handled as tuples of value indexes
    candidates = [
        indexes
        for indexes in product(*(range(len(values)) for values in parameters.values()))
        if is_valid({name: parameters[name][i] for name, i in zip(names, indexes, strict=True)})
    ]
    Random(0).shuffle(candidates)

    covered: set[tuple[int, int, int, int]] = set()
    selected = []

    def pairs(indexes: tuple[int, ...]) -> set[tuple[int, int, int, int]]:
        return {(a, indexes[a], b, indexes[b]) for a, b in combinations(range(len(names)), 2)}

    for a, b in combinations(range(len(names)), 2):
        for i, j in product(range(len(parameters[names[a]])), range(len(parameters[names[b]]))):
            if (a, i, b, j) in covered:
                continue
            matching = [c for c in candidates if c[a] == i and c[b] == j][:NB_CANDIDATES]
            if not matching:
                continue
            best = max(matching, key=lambda c: len(pairs(c) - covered))
            covered |= pairs(best)
            selected.append({name: parameters[name][k] for name, k in zip(names, best, strict=True)})
    return selected
