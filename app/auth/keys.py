"""API keys: creation, storage, lookup and revocation.

Only SHA-256 hashes of keys are written to disk. A raw key is shown once, at creation.
"""

import hashlib
import hmac
import json
import os
import secrets
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from pathlib import Path

from app import config

KEY_PREFIX = "ska_"
KNOWN_TEAMS = frozenset({"hr", "finance", "general"})


@dataclass(frozen=True)
class KeyRecord:
    key_id: str
    team: str
    name: str
    key_hash: str
    revoked: bool
    created: str


@dataclass(frozen=True)
class Caller:
    key_id: str
    team: str


class Unauthorized(Exception):
    """Missing, unknown or revoked key. Carries no detail, so callers learn nothing new."""


def hash_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


class KeyStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or config.API_KEYS_FILE

    def list_records(self) -> list[KeyRecord]:
        if not self.path.exists():
            return []
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        return [KeyRecord(**item) for item in payload["keys"]]

    def _write(self, records: list[KeyRecord]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        # Owner-only permissions: the file holds key hashes and team mappings.
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump({"keys": [asdict(record) for record in records]}, handle, indent=2)
        os.replace(temp, self.path)

    def create(self, team: str, name: str) -> tuple[KeyRecord, str]:
        """Create a key for a team. Returns the stored record and the raw key (not stored)."""
        if team not in KNOWN_TEAMS:
            raise ValueError(f"unknown team {team!r}; expected one of {sorted(KNOWN_TEAMS)}")
        raw_key = KEY_PREFIX + secrets.token_urlsafe(32)
        record = KeyRecord(
            key_id=secrets.token_hex(4),
            team=team,
            name=name,
            key_hash=hash_key(raw_key),
            revoked=False,
            created=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        self._write([*self.list_records(), record])
        return record, raw_key

    def find(self, raw_key: str) -> KeyRecord | None:
        digest = hash_key(raw_key)
        for record in self.list_records():
            if hmac.compare_digest(record.key_hash, digest):
                return record
        return None

    def revoke(self, key_id: str) -> bool:
        """Revoke an active key. Returns False if no active key has that ID."""
        records = self.list_records()
        changed = False
        updated = []
        for record in records:
            if record.key_id == key_id and not record.revoked:
                record = replace(record, revoked=True)
                changed = True
            updated.append(record)
        if changed:
            self._write(updated)
        return changed


def authenticate(raw_key: str | None, store: KeyStore) -> Caller:
    """Map a raw key to a caller. The team comes only from the stored key, never from the request."""
    if not raw_key:
        raise Unauthorized()
    record = store.find(raw_key)
    if record is None or record.revoked:
        raise Unauthorized()
    return Caller(key_id=record.key_id, team=record.team)
