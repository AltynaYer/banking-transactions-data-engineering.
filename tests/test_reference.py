import copy
from collections import Counter
import pytest
from banking.generate import batches
from banking.reference import Reference


def test_deterministic_generator():
    assert batches(1000) == batches(1000)
    assert batches(1000, 12) != batches(1000)


def test_incremental_replay_reconciliation():
    first, second = batches(1000)
    lake = Reference()
    lake.ingest(first)
    assert lake.metrics()["silver_transactions"] == 800
    lake.ingest(second)
    assert lake.metrics() == dict(bronze_unique_events=1003, valid_events=1002,
                                  quarantined_events=1, silver_transactions=1000,
                                  superseded_valid_events=2)
    expected = copy.deepcopy(lake.gold())
    metrics = lake.metrics()
    lake.ingest(second)
    lake.ingest(first)
    assert lake.metrics() == metrics
    assert lake.gold() == expected


def test_late_revision_and_stale_replay():
    first, second = batches(1000)
    lake = Reference()
    lake.ingest(second)
    lake.ingest(first)
    assert lake.silver["T00000001"]["version"] == 2
    assert lake.silver["T00000001"]["status"] == "POSTED"


def test_bad_event_quarantined():
    first, _ = batches(10)
    bad = {**first[0], "event_id": "BAD", "amount_cents": "-1"}
    lake = Reference()
    lake.ingest([bad])
    assert lake.quarantine["BAD"]["reason"] == "INVALID_AMOUNT"
    assert not lake.silver


def test_conflicting_id_fails_without_mutation():
    first, _ = batches(10)
    lake = Reference()
    lake.ingest(first)
    with pytest.raises(ValueError, match="Conflicting event identity"):
        lake.ingest([{**first[0], "amount_cents": "1"}])
    assert len(lake.bronze) == len(first)


def test_revision_conflict():
    first, _ = batches(10)
    lake = Reference()
    with pytest.raises(ValueError, match="Conflicting transaction revision"):
        lake.ingest([first[0], {**first[0], "event_id": "OTHER"}])
    assert not lake.bronze


def test_missing_event_id():
    first, _ = batches(10)
    with pytest.raises(ValueError, match="identity"):
        Reference().ingest([{**first[0], "event_id": ""}])


def test_star_schema_and_kpi_money():
    lake = Reference()
    for delivery in batches(1000):
        lake.ingest(delivery)
    gold = lake.gold()
    fact = gold["fact_transactions"]
    assert len({r["transaction_id"] for r in fact}) == len(fact)
    for dim, key in [("dim_customer", "customer_id"), ("dim_channel", "channel"), ("dim_date", "date_key")]:
        assert {r[key] for r in fact} == {r[key] for r in gold[dim]}
    assert sum(r["transaction_count"] for r in gold["daily_kpis"]) == len(fact)
    for direction in ["DEBIT", "CREDIT"]:
        assert sum(r["amount_cents"] for r in fact if r["direction"] == direction and r["status"] == "POSTED") == sum(
            r["posted_" + direction.lower() + "_cents"] for r in gold["daily_kpis"])


@pytest.mark.parametrize("field,value,expected", [
    ("version", "0", "INVALID_VERSION"), ("event_time", "2025-02-30T00:00:00", "INVALID_EVENT_TIME"),
    ("currency", "EUR", "INVALID_CURRENCY"), ("customer_id", "", "INVALID_CUSTOMER_ID"),
    ("channel", "UNKNOWN", "INVALID_CHANNEL"), ("direction", "OTHER", "INVALID_DIRECTION"),
    ("status", "", "INVALID_STATUS"), ("transaction_id", "", "INVALID_TRANSACTION_ID")])
def test_contract(field, value, expected):
    row = batches(10)[0][0]
    lake = Reference()
    lake.ingest([{**row, field: value}])
    assert lake.quarantine[row["event_id"]]["reason"] == expected
