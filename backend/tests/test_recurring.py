"""Tests for recurring event support."""
import pytest
from datetime import datetime
from app.utils.calendar_helper import (
    to_ics_string,
    parse_ics_to_dict,
    expand_recurring_event,
)


def test_rrule_in_ics_output():
    """RRULE should appear in generated ICS."""
    data = {
        "uid": "test-uid",
        "summary": "Weekly Standup",
        "dtstart": "2026-04-06T09:00:00",
        "dtend": "2026-04-06T09:30:00",
        "rrule": "FREQ=WEEKLY;BYDAY=MO",
    }
    ics = to_ics_string(data)
    assert "RRULE:FREQ=WEEKLY;BYDAY=MO" in ics


def test_rrule_parsed_from_ics():
    """RRULE should be parsed from ICS content."""
    ics = (
        "BEGIN:VCALENDAR\r\n"
        "BEGIN:VEVENT\r\n"
        "UID:test-uid\r\n"
        "SUMMARY:Weekly Standup\r\n"
        "DTSTART:20260406T090000\r\n"
        "DTEND:20260406T093000\r\n"
        "RRULE:FREQ=WEEKLY;BYDAY=MO\r\n"
        "END:VEVENT\r\n"
        "END:VCALENDAR"
    )
    data = parse_ics_to_dict(ics)
    assert data["rrule"] == "FREQ=WEEKLY;BYDAY=MO"
    assert data["summary"] == "Weekly Standup"


def test_expand_weekly_recurring_event():
    """Weekly recurring events should expand into multiple occurrences."""
    data = {
        "uid": "weekly-uid",
        "summary": "Weekly Standup",
        "dtstart": "2026-04-06T09:00:00",
        "dtend": "2026-04-06T09:30:00",
        "rrule": "FREQ=WEEKLY;COUNT=4",
    }

    range_start = datetime(2026, 4, 1)
    range_end = datetime(2026, 5, 15)

    occurrences = expand_recurring_event(data, range_start, range_end)
    assert len(occurrences) == 4

    for occ in occurrences:
        assert occ["summary"] == "Weekly Standup"
        assert occ["recurring"] is True
        assert occ["recurrence_id"] is not None


def test_expand_daily_recurring_event():
    """Daily recurring events should expand correctly."""
    data = {
        "uid": "daily-uid",
        "summary": "Morning Check-in",
        "dtstart": "2026-04-01T08:00:00",
        "dtend": "2026-04-01T08:15:00",
        "rrule": "FREQ=DAILY;COUNT=7",
    }

    range_start = datetime(2026, 3, 30)
    range_end = datetime(2026, 4, 10)

    occurrences = expand_recurring_event(data, range_start, range_end)
    assert len(occurrences) == 7


def test_expand_no_rrule_returns_original():
    """Events without RRULE should return as-is."""
    data = {
        "uid": "single-uid",
        "summary": "One-off Meeting",
        "dtstart": "2026-04-06T09:00:00",
        "dtend": "2026-04-06T10:00:00",
    }

    range_start = datetime(2026, 4, 1)
    range_end = datetime(2026, 5, 1)

    occurrences = expand_recurring_event(data, range_start, range_end)
    assert len(occurrences) == 1
    assert occurrences[0]["uid"] == "single-uid"


def test_expand_preserves_duration():
    """Expanded events should preserve the original event duration."""
    data = {
        "uid": "dur-uid",
        "summary": "2-hour Workshop",
        "dtstart": "2026-04-06T14:00:00",
        "dtend": "2026-04-06T16:00:00",
        "rrule": "FREQ=WEEKLY;COUNT=2",
    }

    range_start = datetime(2026, 4, 1)
    range_end = datetime(2026, 5, 1)

    occurrences = expand_recurring_event(data, range_start, range_end)
    for occ in occurrences:
        start = datetime.fromisoformat(occ["dtstart"])
        end = datetime.fromisoformat(occ["dtend"])
        assert (end - start).total_seconds() == 7200  # 2 hours
