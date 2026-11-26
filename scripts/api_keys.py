"""Manage API keys.

Usage:
  python -m scripts.api_keys create <hr|finance|general> "<name>"
  python -m scripts.api_keys list
  python -m scripts.api_keys revoke <key_id>

A raw key is printed once by `create` and is not stored anywhere. Save it in a password manager.
"""

import sys

from app.auth.keys import KNOWN_TEAMS, KeyStore

USAGE = __doc__


def main(argv: list[str]) -> None:
    if not argv:
        sys.exit(USAGE)
    command, args = argv[0], argv[1:]
    store = KeyStore()

    if command == "create" and len(args) == 2:
        team, name = args
        if team not in KNOWN_TEAMS:
            sys.exit(f"Unknown team {team!r}. Use one of: {', '.join(sorted(KNOWN_TEAMS))}")
        record, raw_key = store.create(team, name)
        print(f"Created key {record.key_id} for team {record.team} ({record.name}).")
        print("Raw key, shown once. It is not saved anywhere, so copy it now:")
        print(raw_key)
    elif command == "list" and not args:
        records = store.list_records()
        if not records:
            print("No keys yet.")
        for record in records:
            status = "REVOKED" if record.revoked else "active"
            print(f"{record.key_id}  {record.team:8}  {status:8}  {record.name}  (created {record.created})")
    elif command == "revoke" and len(args) == 1:
        if store.revoke(args[0]):
            print(f"Revoked key {args[0]}.")
        else:
            sys.exit(f"No active key with id {args[0]!r}.")
    else:
        sys.exit(USAGE)


if __name__ == "__main__":
    main(sys.argv[1:])
