import datetime as dt
from collections.abc import Mapping, Sequence

from backend.src.features.sync.rules import Rating, ended, grade, outlook


def split_ended(rows: Sequence[tuple[str, bool, Rating]]) -> tuple[tuple[Rating, ...], tuple[Rating, ...]]:
    over = [(name, rating) for name, has_ended, rating in rows if has_ended]
    valid = [
        rating
        for name, has_ended, rating in rows
        if not has_ended and not any(name == other and not later(rating, end) for other, end in over)
    ]
    return tuple(valid), tuple(rating for _, rating in over)


def own_rating(written: object, who: str, on: dt.date | None) -> tuple[tuple[Rating, ...], tuple[Rating, ...]]:
    letters = grade(written)
    rating = Rating(letters or "", who, outlook(written), on)
    return (rating,) if letters else (), (rating,) if ended(written) else ()


def rating_of_rows(
    rows: Sequence[Mapping[str, str]], who: str, on: dt.date | None
) -> tuple[tuple[Rating, ...], tuple[Rating, ...]]:
    over = next((row["rating"] for row in rows if ended(row["rating"])), None)
    valid = next((row["rating"] for row in rows if grade(row["rating"])), None)
    return own_rating(over if over is not None else valid, who, on)


def later(rating: Rating, end: Rating) -> bool:
    return rating.rated_on is not None and end.rated_on is not None and rating.rated_on > end.rated_on
