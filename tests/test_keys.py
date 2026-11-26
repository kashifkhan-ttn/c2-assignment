import stat

import pytest

from app.auth.keys import KEY_PREFIX, KeyStore, Unauthorized, authenticate, hash_key


@pytest.fixture
def store(tmp_path):
    return KeyStore(tmp_path / "api_keys.json")


def test_key_is_stored_only_as_hash(store):
    _, raw_key = store.create("hr", "test")
    on_disk = store.path.read_text(encoding="utf-8")
    assert raw_key not in on_disk
    assert hash_key(raw_key) in on_disk


def test_created_key_has_prefix(store):
    _, raw_key = store.create("hr", "test")
    assert raw_key.startswith(KEY_PREFIX)


def test_key_file_is_owner_only(store):
    store.create("hr", "test")
    assert stat.S_IMODE(store.path.stat().st_mode) == 0o600


def test_find_matches_only_the_exact_key(store):
    _, raw_key = store.create("finance", "test")
    assert store.find(raw_key).team == "finance"
    assert store.find(raw_key + "x") is None


def test_authenticate_maps_key_to_team_and_key_id(store):
    record, raw_key = store.create("finance", "test")
    caller = authenticate(raw_key, store)
    assert (caller.team, caller.key_id) == ("finance", record.key_id)


@pytest.mark.parametrize("raw_key", [None, "", "ska_not-a-real-key"])
def test_missing_or_unknown_key_is_unauthorized(store, raw_key):
    store.create("hr", "test")
    with pytest.raises(Unauthorized):
        authenticate(raw_key, store)


def test_no_key_file_means_nothing_authenticates(store):
    assert store.list_records() == []
    with pytest.raises(Unauthorized):
        authenticate("ska_anything", store)


def test_revoked_key_is_unauthorized(store):
    record, raw_key = store.create("hr", "test")
    assert store.revoke(record.key_id) is True
    with pytest.raises(Unauthorized):
        authenticate(raw_key, store)


def test_revoke_unknown_or_already_revoked_returns_false(store):
    record, _ = store.create("hr", "test")
    assert store.revoke("nope") is False
    assert store.revoke(record.key_id) is True
    assert store.revoke(record.key_id) is False


def test_unknown_team_is_rejected(store):
    with pytest.raises(ValueError):
        store.create("admin", "test")
