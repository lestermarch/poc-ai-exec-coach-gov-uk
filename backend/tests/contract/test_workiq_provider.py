"""Contract tests for the Work-IQ provider boundary (contracts/workiq-provider.md)."""

from signals.mock_provider import MockWorkIQProvider
from signals.provider import SIGNAL_FIELDS, WeekProfile, WorkIQProvider


def test_mock_returns_complete_valid_profile():
    profile = MockWorkIQProvider().get_week_profile("demo-user-1")
    assert isinstance(profile, WeekProfile)
    for field_name in SIGNAL_FIELDS:
        assert hasattr(profile, field_name)
    profile.validate()  # ranges valid


def test_time_balance_sums_to_one():
    profile = MockWorkIQProvider().get_week_profile("demo-user-1")
    assert abs(sum(profile.time_balance.values()) - 1.0) <= 0.01


def test_none_path_is_supported():
    provider = MockWorkIQProvider(none_user_ids={"no-data-user"})
    assert provider.get_week_profile("no-data-user") is None


def test_mock_satisfies_protocol():
    assert isinstance(MockWorkIQProvider(), WorkIQProvider)


def test_alternative_provider_is_drop_in():
    """Any object implementing the protocol is accepted with no caller changes (SC-006)."""

    class StubProvider:
        def get_week_profile(self, user_id: str):
            return WeekProfile(
                meeting_count=5,
                meeting_fragmentation=0.2,
                focus_blocks_60min_plus=4,
                time_balance={"meetings": 0.4, "focus": 0.6},
            )

    stub = StubProvider()
    assert isinstance(stub, WorkIQProvider)
    assert stub.get_week_profile("x").meeting_count == 5


def test_invalid_profile_rejected():
    bad = WeekProfile(
        meeting_count=1,
        meeting_fragmentation=2.0,  # out of range
        focus_blocks_60min_plus=1,
        time_balance={"meetings": 1.0},
    )
    try:
        bad.validate()
    except ValueError:
        return
    raise AssertionError("expected ValueError for out-of-range fragmentation")
