"""Tests for the IMP-16 tamper-evident audit chain and its verifier."""

import itertools
import json
from pathlib import Path

import pytest

from observability.audit_chain import (
    GENESIS_PREV_HASH,
    AuditChain,
    ChainBrokenError,
    SubjectVault,
    canonical_json,
    main,
    make_checkpoint,
    read_log,
    record_hash,
    verify_chain,
)

KEY = bytes.fromhex("11" * 32)
DATA = Path(__file__).parent / "data"


def clock():
    ticks = itertools.count()
    return lambda: f"2026-11-03T09:{next(ticks):02d}:00.000+00:00"


@pytest.fixture
def log(tmp_path):
    path = tmp_path / "audit.jsonl"
    chain = AuditChain(path, chain_id="test-chain", clock=clock())
    for n in range(1, 6):
        chain.append({"type": "agent.decision", "n": n, "decision": "ALLOW"})
    return path, chain


def rewrite(path, records):
    path.write_text("".join(json.dumps(r) + "\n" for r in records))


# --- Canonical form ---------------------------------------------------------


def test_canonical_form_sorts_keys_and_drops_whitespace():
    assert canonical_json({"b": 1, "a": [True, None, "x"]}) == b'{"a":[true,null,"x"],"b":1}'


def test_canonical_form_is_independent_of_key_order():
    assert record_hash({"x": 1, "y": {"b": 2, "a": 3}}) == record_hash({"y": {"a": 3, "b": 2}, "x": 1})


def test_canonical_form_sorts_by_utf16_code_units():
    # U+E000 sorts after U+1F600 in UTF-16 (surrogates are 0xD83D...), before it by code point.
    assert canonical_json({"\ue000": 1, "\U0001f600": 2}) == '{"\U0001f600":2,"\ue000":1}'.encode()


def test_canonical_form_keeps_non_ascii_and_escapes_controls():
    assert canonical_json("£5\n") == '"£5\\n"'.encode()


@pytest.mark.parametrize("bad", [1.5, 2**53, {"k": object()}, {1: "x"}])
def test_canonical_form_refuses_values_it_cannot_fix(bad):
    with pytest.raises(ValueError):
        canonical_json(bad)


def test_writer_refuses_floats(log):
    _, chain = log
    with pytest.raises(ValueError):
        chain.append({"type": "agent.decision", "amount": 450.00})


# --- Genesis and a clean chain -----------------------------------------------


def test_clean_chain_verifies(log):
    path, chain = log
    records = read_log(path)
    result = verify_chain(records)
    assert result.ok, result
    assert result.records == 6
    assert result.head_hash == chain.head["record_hash"]


def test_first_record_is_genesis(log):
    path, _ = log
    first = read_log(path)[0]
    assert first["seq"] == 0
    assert first["prev_hash"] == GENESIS_PREV_HASH
    assert first["event"]["type"] == "chain.genesis"


def test_missing_genesis_is_detected(log):
    path, _ = log
    records = read_log(path)[1:]
    result = verify_chain(records)
    assert not result.ok and result.first_bad == 0


def test_empty_log_does_not_verify():
    assert not verify_chain([]).ok


# --- Tampering ---------------------------------------------------------------


def test_tampered_record_is_reported(log):
    path, _ = log
    records = read_log(path)
    records[3]["event"]["decision"] = "DENY"
    result = verify_chain(records)
    assert not result.ok
    assert result.first_bad == 3
    assert "record_hash" in result.reason


def test_tampered_record_with_recomputed_hash_breaks_the_next_link(log):
    path, _ = log
    records = read_log(path)
    records[3]["event"]["decision"] = "DENY"
    records[3]["record_hash"] = record_hash(records[3])
    result = verify_chain(records)
    assert not result.ok
    assert result.first_bad == 4
    assert "prev_hash" in result.reason


def test_deleted_record_is_detected(log):
    path, _ = log
    records = read_log(path)
    del records[2]
    result = verify_chain(records)
    assert not result.ok and result.first_bad == 2


def test_reordered_records_are_detected(log):
    path, _ = log
    records = read_log(path)
    records[2], records[3] = records[3], records[2]
    result = verify_chain(records)
    assert not result.ok and result.first_bad == 2


def test_spliced_genesis_is_detected(log):
    path, _ = log
    records = read_log(path)
    records[2]["event"] = {"type": "chain.genesis"}
    records[2]["record_hash"] = record_hash(records[2])
    assert not verify_chain(records[:3]).ok


# --- Truncation and full rewrite: only an anchor outside the store catches these


def test_truncated_tail_verifies_without_an_anchor(log):
    path, _ = log
    records = read_log(path)
    assert verify_chain(records[:4]).ok  # why the head has to be anchored elsewhere


def test_truncated_tail_is_detected_by_a_checkpoint(log):
    path, chain = log
    checkpoint = chain.checkpoint(KEY)
    records = read_log(path)
    result = verify_chain(records[:4], [checkpoint], KEY)
    assert not result.ok
    assert "removed" in result.reason


def test_full_rewrite_is_detected_by_a_checkpoint(log):
    path, chain = log
    checkpoint = chain.checkpoint(KEY)
    records = read_log(path)
    # The attacker changes record 3 and recomputes every hash after it.
    records[3]["event"]["decision"] = "DENY"
    prev = records[2]["record_hash"]
    for rec in records[3:]:
        rec["prev_hash"] = prev
        rec["record_hash"] = prev = record_hash(rec)
    assert verify_chain(records).ok  # internally consistent...
    result = verify_chain(records, [checkpoint], KEY)
    assert not result.ok  # ...but not the chain that was anchored
    assert result.first_bad == checkpoint["seq"]


def test_forged_checkpoint_is_rejected(log):
    path, chain = log
    checkpoint = chain.checkpoint(KEY)
    checkpoint["seq"] = 2
    checkpoint["record_hash"] = read_log(path)[2]["record_hash"]
    result = verify_chain(read_log(path), [checkpoint], KEY)
    assert not result.ok and "signature" in result.reason


def test_checkpoints_need_a_key(log):
    path, chain = log
    assert not verify_chain(read_log(path), [chain.checkpoint(KEY)]).ok


def test_checkpoint_from_another_chain_is_rejected(log, tmp_path):
    path, _ = log
    other = AuditChain(tmp_path / "other.jsonl", chain_id="other-chain", clock=clock())
    result = verify_chain(read_log(path), [make_checkpoint(other.head, KEY)], KEY)
    assert not result.ok and "another chain" in result.reason


# --- Restart ----------------------------------------------------------------


def test_restart_continues_the_chain(log):
    path, chain = log
    head = chain.head
    resumed = AuditChain(path, clock=clock())
    marker = resumed.head
    assert marker["event"] == {"type": "chain.resumed", "after_seq": head["seq"]}
    assert marker["seq"] == head["seq"] + 1
    assert marker["prev_hash"] == head["record_hash"]
    assert marker["chain_id"] == "test-chain"
    resumed.append({"type": "agent.decision", "n": 6, "decision": "ALLOW"})
    result = verify_chain(read_log(path))
    assert result.ok and result.records == 8


def test_checkpoint_before_restart_still_holds_after(log):
    path, chain = log
    checkpoint = chain.checkpoint(KEY)
    AuditChain(path, clock=clock()).append({"type": "agent.decision", "n": 6})
    assert verify_chain(read_log(path), [checkpoint], KEY).ok


def test_restart_refuses_a_broken_chain(log):
    path, _ = log
    records = read_log(path)
    records[3]["event"]["decision"] = "DENY"
    rewrite(path, records)
    with pytest.raises(ChainBrokenError):
        AuditChain(path)


def test_restart_refuses_a_half_written_last_line(log):
    path, _ = log
    with path.open("a") as f:
        f.write('{"seq": 6, "ts": "2026-11-')
    with pytest.raises(ChainBrokenError):
        AuditChain(path)


# --- Erasure (ARC-11) -------------------------------------------------------


def test_erasure_does_not_break_the_chain(tmp_path):
    vault = SubjectVault()
    path = tmp_path / "audit.jsonl"
    chain = AuditChain(path, chain_id="erasure", clock=clock())
    ref = vault.store("40129387", {"email": "j.smith@example.com"})
    chain.append({"type": "agent.decision", "customer": ref, "decision": "ALLOW"})
    checkpoint = chain.checkpoint(KEY)

    assert "40129387" not in path.read_text()
    assert "j.smith" not in path.read_text()
    assert vault.lookup("40129387") == {"email": "j.smith@example.com"}

    vault.erase("40129387")

    assert vault.lookup("40129387") is None
    assert vault.pseudonym("40129387") != ref  # a new key: old entries can no longer be linked
    assert verify_chain(read_log(path), [checkpoint], KEY).ok


# --- Command line and the exercise file --------------------------------------


def test_cli_reports_the_altered_record_in_the_exercise_log(capsys):
    assert main(["verify", str(DATA / "tampered-audit.jsonl")]) == 1
    assert "position 3" in capsys.readouterr().out


def test_cli_accepts_a_clean_log(log, capsys):
    path, _ = log
    assert main(["verify", str(path)]) == 0
    assert capsys.readouterr().out.startswith("OK: 6 records")
