"""The single access gate: decides which document teams a caller may see.

Every search and lookup must call `allowed_teams` and apply the result as a filter in
server code. Nothing in a prompt or a user question can widen it.
"""

SHARED_TEAM = "all"
RESTRICTED_TEAMS = frozenset({"hr", "finance"})


def allowed_teams(team: str | None) -> list[str]:
    """Return the document team tags visible to a caller's team.

    Deny by default: unknown, empty or "general" teams see only shared ("all") documents.
    """
    normalized = (team or "").strip().lower()
    if normalized in RESTRICTED_TEAMS:
        return [normalized, SHARED_TEAM]
    return [SHARED_TEAM]
