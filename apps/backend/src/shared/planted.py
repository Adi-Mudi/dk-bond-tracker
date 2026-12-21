"""Planted on purpose: code that no test runs."""


def planted(number: int) -> int:
    if number > 1:
        return number * 2
    if number < 0:
        return number * 3
    return number
