"""A timeout is never a "Not Found" (FEAT-009 AC-2, task 699)."""

import threading

import pytest
from backend.src.features.sync import service
from backend.src.features.sync.rules import SourceFailed
from backend.src.shared.errors import UpstreamFailed
from stored import MERGED, Phone, bond_a, whole_bond
from test_feat047_sync import finished, sync

KNOWN = tuple(table for table in MERGED if table != "source_snapshot")


@pytest.fixture
def phone(tmp_path, monkeypatch):
    return Phone(tmp_path, monkeypatch)


@pytest.mark.parametrize("who", ["bse", "indiabondinfo"])
def test_FEAT009_AC2_TC208_a_website_that_gave_up_in_a_fetch_is_no_not_found(phone, who):
    phone.fetch(bond_a())
    before = phone.content(*KNOWN)
    with pytest.raises(UpstreamFailed):
        phone.fetch(**{who: SourceFailed("timeout")})
    assert phone.content(*KNOWN) == before


def test_FEAT009_AC2_TC208_our_own_stop_is_no_not_found(phone, monkeypatch):
    real = service.Round
    monkeypatch.setattr(service, "Round", lambda *of: quick(real(*of)))
    release = threading.Event()
    phone.fetch(bond_a())
    before = phone.content(*KNOWN)
    try:
        with pytest.raises(UpstreamFailed):
            phone.fetch(bse=lambda: release.wait(10) and None)
    finally:
        release.set()
    assert phone.content(*KNOWN) == before


def quick(asking):
    until = service.time.monotonic() + 0.5
    asking._time_left = lambda: until - service.time.monotonic()
    return asking


def test_FEAT009_AC2_TC208_a_timeout_in_a_sync_is_no_not_found(engine, clock):
    engine.saved(whole_bond("nsdl"))
    before = engine.bonds().json
    engine.websites()
    engine.answers["bse"] = SourceFailed("timeout")
    sync(engine)
    assert (finished(engine)["failure"], engine.bonds().json) == ("websites", before)


@pytest.mark.parametrize("kind", ["unreachable", "blocked", "server_error"])
def test_FEAT009_AC2_TC208_every_other_fault_stays_a_not_found(phone, kind):
    assert phone.fetch(bse=SourceFailed(kind)) is None
