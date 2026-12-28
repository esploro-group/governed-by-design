"""
Tamper-evident audit chain: writer, checkpoints and verifier.
Reference: Implementation & Operations, IMP-16 (Audit Trail Implementation);
Architecture, ARC-3 and ARC-11 (audit logging, erasure).

Standard library only. The store is a JSON Lines file, one record per line:

    {"seq": 3, "ts": "...", "chain_id": "...", "event": {...},
     "prev_hash": "<hex>", "record_hash": "<hex>"}

- ``record_hash`` is SHA-256 over the canonical form of the record without
  its ``record_hash`` field. The canonical form is RFC 8785 (JSON
  Canonicalization Scheme) restricted to strings, integers within +/-2**53,
  booleans, null, arrays and objects. Floats are refused rather than
  canonicalised: put amounts in minor units or as decimal strings.
- Record 0 is a genesis record (event type ``chain.genesis``) whose
  ``prev_hash`` is 64 zeros. Every later record's ``prev_hash`` is the
  previous record's ``record_hash`` and its ``seq`` is one more.
- On restart the writer verifies the existing chain, appends a
  ``chain.resumed`` record linked to the last good record, and refuses to
  append to a chain that does not verify.
- ``make_checkpoint`` signs (chain id, seq, record_hash) of the head. Keep
  checkpoints outside the store (write-once storage, another team's system,
  a timestamping service). A writer who can rewrite the whole store can
  recompute every hash; only an anchored head shows that.
- Personal data stays out of the chain (ARC-11): events carry a keyed hash
  (HMAC) of the identifier under a per-subject key, and the details live in
  a separate store. Erasure deletes the details and the subject key; no
  hashed byte changes, so the chain still verifies.

Checkpoints here use HMAC-SHA256 so the example needs no extra packages.
The checkpoint key must not be available to the writer, or the writer can
forge checkpoints too; in production prefer an asymmetric signature (for
example Ed25519) or an external timestamping or transparency service.

Run ``python -m observability.audit_chain verify <log.jsonl> [checkpoints.jsonl]``
to check a file.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

GENESIS_PREV_HASH = "0" * 64
GENESIS_EVENT = "chain.genesis"
RESUMED_EVENT = "chain.resumed"
MAX_SAFE_INT = 2**53 - 1


# --- Canonical form ---------------------------------------------------------


def canonical_json(value: Any) -> bytes:
    """RFC 8785 canonical JSON for the subset described in the module docstring."""
    return _canon(value).encode("utf-8")


def _canon(value: Any) -> str:
    if value is None or isinstance(value, bool):
        return json.dumps(value)
    if isinstance(value, int):
        if abs(value) > MAX_SAFE_INT:
            raise ValueError(f"integer {value} is outside +/-2**53; store it as a string")
        return str(value)
    if isinstance(value, float):
        raise ValueError("floats are not allowed in audit records; use integers or decimal strings")
    if isinstance(value, str):
        # json.dumps with ensure_ascii=False escapes exactly what RFC 8785 escapes.
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list | tuple):
        return "[" + ",".join(_canon(v) for v in value) + "]"
    if isinstance(value, Mapping):
        if not all(isinstance(k, str) for k in value):
            raise ValueError("object keys must be strings")
        # RFC 8785 sorts keys by their UTF-16 code units, not by code points.
        keys = sorted(value, key=lambda k: k.encode("utf-16-be"))
        return "{" + ",".join(_canon(k) + ":" + _canon(value[k]) for k in keys) + "}"
    raise ValueError(f"type {type(value).__name__} is not allowed in audit records")


def record_hash(record: Mapping[str, Any]) -> str:
    """SHA-256 over the canonical record, excluding its own ``record_hash``."""
    body = {k: v for k, v in record.items() if k != "record_hash"}
    return hashlib.sha256(canonical_json(body)).hexdigest()


# --- Verifier ---------------------------------------------------------------


@dataclass(frozen=True)
class VerifyResult:
    ok: bool
    records: int
    head_hash: str | None
    first_bad: int | None = None  # 0-based position in the file, if a record is bad
    reason: str = ""

    def __str__(self) -> str:
        if self.ok:
            return f"OK: {self.records} records, head {self.head_hash}"
        where = f"record at position {self.first_bad}: " if self.first_bad is not None else ""
        return f"BROKEN: {where}{self.reason}"


def verify_chain(
    records: Iterable[Mapping[str, Any]],
    checkpoints: Iterable[Mapping[str, Any]] = (),
    checkpoint_key: bytes | None = None,
) -> VerifyResult:
    """Walk the chain and report the first broken record.

    With checkpoints, also check each one is validly signed and that the
    record at its ``seq`` exists and has its ``record_hash``. That catches a
    full rewrite and a truncated tail up to the latest checkpoint. Records
    appended after the latest checkpoint are only as safe as the store.
    """
    records = list(records)
    expected_prev = GENESIS_PREV_HASH
    chain_id = None
    for i, rec in enumerate(records):
        if rec.get("seq") != i:
            return VerifyResult(False, i, None, i, f"seq is {rec.get('seq')!r}, expected {i}")
        if rec.get("prev_hash") != expected_prev:
            return VerifyResult(False, i, None, i, "prev_hash does not match the previous record's hash")
        try:
            computed = record_hash(rec)
        except ValueError as exc:
            return VerifyResult(False, i, None, i, f"not canonicalisable: {exc}")
        if rec.get("record_hash") != computed:
            return VerifyResult(False, i, None, i, "record_hash does not match the record's content")
        event_type = (rec.get("event") or {}).get("type")
        if i == 0:
            if event_type != GENESIS_EVENT:
                return VerifyResult(False, 0, None, 0, "first record is not a genesis record")
            chain_id = rec.get("chain_id")
        elif event_type == GENESIS_EVENT:
            return VerifyResult(False, i, None, i, "second genesis record inside the chain")
        if rec.get("chain_id") != chain_id:
            return VerifyResult(False, i, None, i, "chain_id differs from the genesis record")
        expected_prev = computed

    if not records:
        return VerifyResult(False, 0, None, None, "empty log: no genesis record")
    head = records[-1]["record_hash"]

    n = len(records)
    for cp in checkpoints:
        seq = cp.get("seq")
        if checkpoint_key is None:
            return VerifyResult(False, n, head, None, "checkpoints given without a key")
        if not verify_checkpoint(cp, checkpoint_key):
            return VerifyResult(False, n, head, None, f"checkpoint at seq {seq} has a bad signature")
        if cp.get("chain_id") != chain_id:
            return VerifyResult(False, n, head, None, f"checkpoint at seq {seq} is for another chain")
        if seq >= n:
            reason = f"log ends at seq {n - 1} but a checkpoint covers seq {seq}: records were removed"
            return VerifyResult(False, n, head, None, reason)
        if records[seq]["record_hash"] != cp["record_hash"]:
            return VerifyResult(False, n, head, seq, "record does not match the anchored checkpoint")

    return VerifyResult(True, len(records), head)


# --- Checkpoints (anchoring the head outside the store) ---------------------


def _checkpoint_body(cp: Mapping[str, Any]) -> bytes:
    return canonical_json({k: cp[k] for k in ("chain_id", "seq", "record_hash", "ts")})


def make_checkpoint(record: Mapping[str, Any], key: bytes, ts: str | None = None) -> dict[str, Any]:
    cp = {
        "chain_id": record["chain_id"],
        "seq": record["seq"],
        "record_hash": record["record_hash"],
        "ts": ts or _now(),
    }
    cp["sig"] = hmac.new(key, _checkpoint_body(cp), hashlib.sha256).hexdigest()
    return cp


def verify_checkpoint(cp: Mapping[str, Any], key: bytes) -> bool:
    try:
        expected = hmac.new(key, _checkpoint_body(cp), hashlib.sha256).hexdigest()
    except (KeyError, ValueError):
        return False
    return hmac.compare_digest(expected, str(cp.get("sig", "")))


# --- Writer -----------------------------------------------------------------


class ChainBrokenError(RuntimeError):
    """Raised when the writer is asked to append to a chain that does not verify."""


class AuditChain:
    """Append-only writer over a JSON Lines file.

    Opening an existing file verifies it first, then appends a
    ``chain.resumed`` record, so a restart is visible in the trail. A file
    that does not verify (including a half-written last line after a crash)
    is not repaired silently: the writer raises and someone investigates.
    """

    def __init__(self, path: str | Path, chain_id: str | None = None, clock=None):
        self.path = Path(path)
        self._clock = clock or _now
        existing = read_log(self.path) if self.path.exists() else []
        if existing:
            result = verify_chain(existing)
            if not result.ok:
                raise ChainBrokenError(f"refusing to append to {self.path}: {result}")
            last = existing[-1]
            self.chain_id = last["chain_id"]
            self._seq = last["seq"] + 1
            self._prev = last["record_hash"]
            self.head = last
            self.append({"type": RESUMED_EVENT, "after_seq": last["seq"]})
        else:
            self.chain_id = chain_id or secrets.token_hex(8)
            self._seq = 0
            self._prev = GENESIS_PREV_HASH
            self.head = None
            self.append({"type": GENESIS_EVENT})

    def append(self, event: Mapping[str, Any]) -> dict[str, Any]:
        if "type" not in event:
            raise ValueError("event needs a 'type'")
        rec: dict[str, Any] = {
            "seq": self._seq,
            "ts": self._clock(),
            "chain_id": self.chain_id,
            "event": dict(event),
            "prev_hash": self._prev,
        }
        rec["record_hash"] = record_hash(rec)  # also refuses floats and other non-canonical values
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
            f.flush()
        self._seq += 1
        self._prev = rec["record_hash"]
        self.head = rec
        return rec

    def checkpoint(self, key: bytes) -> dict[str, Any]:
        """Sign the current head. Store the result outside this file."""
        return make_checkpoint(self.head, key, self._clock())


def read_log(path: str | Path) -> list[dict[str, Any]]:
    out = []
    with Path(path).open(encoding="utf-8") as f:
        for n, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ChainBrokenError(f"{path}: line {n} is not valid JSON ({exc.msg})") from exc
    return out


# --- Personal data held outside the chain (ARC-11) --------------------------


class SubjectVault:
    """Per-subject keys and personal details, kept apart from the chain.

    ``pseudonym`` returns HMAC-SHA256(subject key, identifier). The audit
    event stores only that value. ``erase`` deletes the subject's key and
    details: the pseudonym in the chain can no longer be linked to the
    person by anyone, and the chain still verifies because no hashed byte
    changed. This vault is an in-memory sketch; a real one is a database
    with its own access control, retention and backups (whose erasure also
    has to be handled).
    """

    def __init__(self) -> None:
        self._keys: dict[str, bytes] = {}
        self._details: dict[str, dict[str, Any]] = {}

    def pseudonym(self, subject_id: str) -> str:
        key = self._keys.setdefault(subject_id, secrets.token_bytes(32))
        return hmac.new(key, subject_id.encode("utf-8"), hashlib.sha256).hexdigest()

    def store(self, subject_id: str, details: Mapping[str, Any]) -> str:
        ref = self.pseudonym(subject_id)
        self._details.setdefault(ref, {}).update(details)
        return ref

    def lookup(self, subject_id: str) -> dict[str, Any] | None:
        if subject_id not in self._keys:
            return None
        return self._details.get(self.pseudonym(subject_id))

    def erase(self, subject_id: str) -> None:
        if subject_id in self._keys:
            self._details.pop(self.pseudonym(subject_id), None)
            del self._keys[subject_id]


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def main(argv: list[str] | None = None) -> int:
    """``verify LOG [CHECKPOINTS]``; the checkpoint key is read from AUDIT_CHECKPOINT_KEY (hex)."""
    import os

    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) not in (2, 3) or args[0] != "verify":
        print("usage: python -m observability.audit_chain verify LOG.jsonl [CHECKPOINTS.jsonl]", file=sys.stderr)
        return 2
    try:
        records = read_log(args[1])
    except ChainBrokenError as exc:
        print(f"BROKEN: {exc}")
        return 1
    checkpoints: list[dict[str, Any]] = []
    key = None
    if len(args) == 3:
        checkpoints = read_log(args[2])
        key_hex = os.environ.get("AUDIT_CHECKPOINT_KEY", "")
        if not key_hex:
            print("set AUDIT_CHECKPOINT_KEY (hex) to check checkpoints", file=sys.stderr)
            return 2
        key = bytes.fromhex(key_hex)
    result = verify_chain(records, checkpoints, key)
    print(result)
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
