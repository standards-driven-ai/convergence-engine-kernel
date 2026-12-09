"""Times in UTC: finding a time written with another offset, and writing every time in UTC with Z."""

import datetime

import pytest
import yaml

from convergence_engine_kernel.utc_times import UTCTimeDumper, as_aware_time, is_utc, times_not_in_utc, utc_text

PACIFIC = datetime.timezone(datetime.timedelta(hours=-8))
NOON_UTC = datetime.datetime(2026, 12, 4, 12, 0, tzinfo=datetime.UTC)


class TestAsAwareTime:
    @pytest.mark.parametrize("value", [NOON_UTC, "2026-12-04T12:00:00Z", "2026-12-04T04:00:00-08:00"])
    def test_a_time_with_an_offset_is_read(self, value: object) -> None:
        assert as_aware_time(value) == NOON_UTC

    @pytest.mark.parametrize("value", ["2026-12-04T12:00:00", "2026-12-04", "Tuesday", datetime.date(2026, 12, 4), 3, None])
    def test_anything_else_is_not_a_time(self, value: object) -> None:
        assert as_aware_time(value) is None


class TestIsUtc:
    def test_only_a_zero_offset_is_utc(self) -> None:
        assert is_utc(NOON_UTC)
        assert is_utc(NOON_UTC.astimezone(datetime.timezone(datetime.timedelta(0))))
        assert not is_utc(NOON_UTC.astimezone(PACIFIC))


class TestTimesNotInUtc:
    def test_each_time_with_another_offset_is_named_by_where_it_sits(self) -> None:
        fields = {
            "decided_on": datetime.date(2026, 12, 4),
            "ratified": {"stated_at": "2026-12-04T04:00:00-08:00", "ratified_on": "2026-12-04"},
            "runs": [{"started_at": NOON_UTC}, {"started_at": NOON_UTC.astimezone(PACIFIC)}],
            "title": "Times at 2026-12-04T04:00:00-08:00",
        }
        assert times_not_in_utc(fields) == ["ratified.stated_at", "runs[2].started_at"]

    @pytest.mark.parametrize("value", [{"at": NOON_UTC}, {"at": "2026-12-04T12:00:00+00:00"}, {"at": "2026-12-04T12:00:00"}, [], "x"])
    def test_utc_and_times_without_an_offset_are_not_named(self, value: object) -> None:
        assert times_not_in_utc(value) == []


class TestWritingTimes:
    def test_utc_text_ends_in_z(self) -> None:
        assert utc_text(NOON_UTC.astimezone(PACIFIC)) == "2026-12-04T12:00:00Z"

    def test_the_dumper_writes_a_plain_utc_time_that_reads_back(self) -> None:
        text = yaml.dump({"at": NOON_UTC.astimezone(PACIFIC), "items": {"a": 1}}, Dumper=UTCTimeDumper, default_flow_style=None)
        assert text == "at: 2026-12-04T12:00:00Z\nitems: {a: 1}\n"
        assert yaml.safe_load(text)["at"] == NOON_UTC

    def test_a_mapping_holding_a_time_is_written_in_block_style(self) -> None:
        text = yaml.dump([{"item_slug": "a", "appended_at": NOON_UTC}], Dumper=UTCTimeDumper, default_flow_style=None, sort_keys=False)
        assert text == "- item_slug: a\n  appended_at: 2026-12-04T12:00:00Z\n"
