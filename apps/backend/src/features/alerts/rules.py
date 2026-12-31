"""What one alert is."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Alert:
    row: str
    raised_at: int
    severity: str
    title: str | None
    body: str | None
    message: str
    is_read: int
    direction: str | None
    agency: str | None
    agency_name: str | None
    before: str | None
    to: str | None
    on: str | None
    isin: str | None
    bond_id: str | None
    company: str | None
