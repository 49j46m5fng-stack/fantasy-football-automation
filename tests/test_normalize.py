import pytest

from src.normalize import (
    NormalizationError,
    get_starting_player_ids,
    normalize_rosters,
    pair_matchups,
)


LEAGUE_KEY = "goats"
LEAGUE_ID = "1400610465024839680"


def test_normalize_rosters_connects_owner_to_user() -> None:
    users = [
        {
            "user_id": "user-123",
            "display_name": "Tim",
        }
    ]

    rosters = [
        {
            "roster_id": 1,
            "owner_id": "user-123",
        }
    ]

    normalized = normalize_rosters(
        LEAGUE_KEY,
        LEAGUE_ID,
        users,
        rosters,
    )

    assert len(normalized) == 1

    roster = normalized[0]

    assert roster.roster_id == 1
    assert roster.owner_id == "user-123"
    assert roster.manager_name == "Tim"


def test_unknown_owner_is_marked_explicitly() -> None:
    users = []

    rosters = [
        {
            "roster_id": 1,
            "owner_id": "missing-user",
        }
    ]

    normalized = normalize_rosters(
        LEAGUE_KEY,
        LEAGUE_ID,
        users,
        rosters,
    )

    assert normalized[0].manager_name == "UNKNOWN"


def test_two_records_with_same_matchup_id_are_opponents() -> None:
    raw_matchups = [
        {
            "roster_id": 3,
            "matchup_id": 2,
        },
        {
            "roster_id": 8,
            "matchup_id": 2,
        },
    ]

    matchups = pair_matchups(
        LEAGUE_KEY,
        LEAGUE_ID,
        week=1,
        matchup_records=raw_matchups,
    )

    assert len(matchups) == 1

    matchup = matchups[0]

    assert matchup.roster_a_id == 3
    assert matchup.roster_b_id == 8

    assert matchup.opponent_of(3) == 8
    assert matchup.opponent_of(8) == 3


def test_matchup_requires_exactly_two_rosters() -> None:
    raw_matchups = [
        {
            "roster_id": 3,
            "matchup_id": 2,
        }
    ]

    with pytest.raises(
        NormalizationError,
        match="exactly 2 rosters",
    ):
        pair_matchups(
            LEAGUE_KEY,
            LEAGUE_ID,
            week=1,
            matchup_records=raw_matchups,
        )


def test_opponent_lookup_rejects_unrelated_roster() -> None:
    raw_matchups = [
        {
            "roster_id": 3,
            "matchup_id": 2,
        },
        {
            "roster_id": 8,
            "matchup_id": 2,
        },
    ]

    matchup = pair_matchups(
        LEAGUE_KEY,
        LEAGUE_ID,
        week=1,
        matchup_records=raw_matchups,
    )[0]

    with pytest.raises(
        ValueError,
        match="is not part of matchup",
    ):
        matchup.opponent_of(99)

def test_empty_starting_slots_are_not_player_ids() -> None:
    record = {
        "starters": [
            "player-1",
            "0",
            None,
            "player-2",
        ]
    }

    starters = get_starting_player_ids(record)

    assert starters == [
        "player-1",
        "player-2",
    ]


def test_missing_starters_becomes_empty_list() -> None:
    assert get_starting_player_ids({}) == []

def test_playoff_bye_is_not_fabricated_into_a_matchup() -> None:
    records = [
        {"roster_id": 1, "matchup_id": 42},
        {"roster_id": 2, "matchup_id": 42},
        {"roster_id": 3, "matchup_id": None},
        {"roster_id": 4, "matchup_id": None},
    ]
    matchups = pair_matchups(LEAGUE_KEY, LEAGUE_ID, 15, records)
    assert len(matchups) == 1
    assert (matchups[0].roster_a_id, matchups[0].roster_b_id) == (1, 2)


def test_missing_matchup_id_is_still_rejected() -> None:
    with pytest.raises(NormalizationError, match="valid integer matchup_id"):
        pair_matchups(
            LEAGUE_KEY, LEAGUE_ID, 15,
            [{"roster_id": 3}],
        )


def test_playoff_bye_does_not_hide_orphaned_matchups() -> None:
    with pytest.raises(NormalizationError, match="exactly 2 rosters"):
        pair_matchups(
            LEAGUE_KEY, LEAGUE_ID, 15,
            [
                {"roster_id": 1, "matchup_id": 9},
                {"roster_id": 2, "matchup_id": None},
            ],
        )
