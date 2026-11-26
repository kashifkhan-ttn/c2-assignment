import pytest

from app.retrieval.access import allowed_teams


@pytest.mark.parametrize(
    ("team", "expected"),
    [
        ("hr", ["hr", "all"]),
        ("finance", ["finance", "all"]),
        ("HR", ["hr", "all"]),
        ("  Finance ", ["finance", "all"]),
        ("general", ["all"]),
        ("all", ["all"]),
        ("unknown-team", ["all"]),
        ("", ["all"]),
        (None, ["all"]),
    ],
)
def test_allowed_teams(team, expected):
    assert allowed_teams(team) == expected
