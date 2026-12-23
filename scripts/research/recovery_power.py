"""Design sensitivity only. Inputs are assumptions, never empirical estimates."""

from functools import lru_cache
from math import comb, fsum


@lru_cache(None)
def critical(n):
    """Largest lower-tail count for a two-sided exact sign test at 0.05."""
    total = 0
    for k in range(n // 2 + 1):
        total += comb(n, k)
        if 40 * total > 2**n:
            return k - 1
    raise AssertionError("Unreachable")


def mass(n, k, p):
    return comb(n, k) * p**k * (1 - p)**(n - k)


@lru_cache(None)
def conditional_power(n, win):
    c = critical(n)
    return fsum(mass(n, k, win) + mass(n, n-k, win) for k in range(c+1))


def power(n, win, tie):
    """Unconditional power, including random ties in a fixed group count."""
    if type(n) is not int or not 1 <= n <= 500 or not 0 <= tie <= 1 or not 0 <= win <= 1:
        raise ValueError("Use 1 to 500 groups and probabilities in [0, 1]")
    return fsum(mass(n, m, 1-tie) * conditional_power(m, win) for m in range(n+1))


if __name__ == "__main__":
    print("Independent groups | conditional win probability | tie probability | power")
    for n in (24, 48, 96, 144):
        for win in (0.65, 0.75):
            for tie in (0.25, 0.50):
                print(n, win, tie, round(power(n, win, tie), 4))
