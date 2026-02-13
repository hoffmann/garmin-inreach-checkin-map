#!/usr/bin/env python3
"""Tests for imap_mail_poll.py."""

import json
import os
import tempfile
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from unittest import mock

import pytest

import imap_mail_poll

SAMPLE_BODY = """\
Brauche eine Wettervorhersage.

View the location or send a reply to Peter Hoffmann:
https://inreachlink.com/xxx

Peter Hoffmann sent this message from: Lat 48.996386 Lon 8.468849

Do not reply directly to this message.

This message was sent to you using the inReach two-way satellite communicator with GPS. To learn more, visit http://explore.garmin.com/inreach.
"""

SAMPLE_DATE = "Thu, 13 Feb 2026 10:15:00 +0100"


def make_plain_email(body=SAMPLE_BODY, date=SAMPLE_DATE, subject="inReach message from Peter"):
    """Build a simple single-part email as raw bytes."""
    msg = MIMEText(body, "plain", "utf-8")
    msg["Date"] = date
    msg["From"] = "no.reply.inreach@garmin.com"
    msg["Subject"] = subject
    return msg.as_bytes()


def make_multipart_email(body=SAMPLE_BODY, date=SAMPLE_DATE):
    """Build a multipart email with text/plain and text/html parts."""
    msg = MIMEMultipart("alternative")
    msg["Date"] = date
    msg["From"] = "no.reply.inreach@garmin.com"
    msg["Subject"] = "inReach message from Peter"
    msg.attach(MIMEText(body, "plain", "utf-8"))
    msg.attach(MIMEText(f"<html><body>{body}</body></html>", "html", "utf-8"))
    return msg.as_bytes()


# --- parse_body tests ---


class TestParseBody:
    def test_extracts_message_lat_lon_url(self):
        message, lat, lon = imap_mail_poll.parse_body(SAMPLE_BODY)
        assert message == "Brauche eine Wettervorhersage."
        assert lat == pytest.approx(48.996386)
        assert lon == pytest.approx(8.468849)

    def test_negative_coordinates(self):
        body = "Hello\n\nSent from: Lat -33.8688 Lon -151.2093\n"
        message, lat, lon = imap_mail_poll.parse_body(body)
        assert message == "Hello"
        assert lat == pytest.approx(-33.8688)
        assert lon == pytest.approx(-151.2093)

    def test_no_coordinates(self):
        body = "Just a message without coordinates.\n"
        message, lat, lon = imap_mail_poll.parse_body(body)
        assert message == "Just a message without coordinates."
        assert lat is None
        assert lon is None

    def test_boilerplate_first_line_is_ignored(self):
        body = "View the location or send a reply to Peter:\nhttps://inreachlink.com/abc\n\nLat 10.0 Lon 20.0\n"
        message, lat, lon = imap_mail_poll.parse_body(body)
        assert message == ""


    def test_empty_body(self):
        message, lat, lon = imap_mail_poll.parse_body("")
        assert message == ""
        assert lat is None
        assert lon is None


# --- parse_timestamp tests ---


class TestParseTimestamp:
    def test_converts_to_utc(self):
        msg = MIMEText("test")
        msg["Date"] = "Thu, 13 Feb 2026 10:15:00 +0100"
        ts = imap_mail_poll.parse_timestamp(msg)
        assert ts == "2026-02-13T09:15:00Z"

    def test_already_utc(self):
        msg = MIMEText("test")
        msg["Date"] = "Thu, 13 Feb 2026 09:15:00 +0000"
        ts = imap_mail_poll.parse_timestamp(msg)
        assert ts == "2026-02-13T09:15:00Z"

    def test_missing_date(self):
        msg = MIMEText("test")
        ts = imap_mail_poll.parse_timestamp(msg)
        assert ts is None


# --- parse_email tests ---


class TestParseEmail:
    def test_plain_email(self):
        raw = make_plain_email()
        entry = imap_mail_poll.parse_email(raw)
        assert entry is not None
        assert entry["timestamp"] == "2026-02-13T09:15:00Z"
        assert entry["lat"] == pytest.approx(48.996386)
        assert entry["lon"] == pytest.approx(8.468849)
        assert entry["msg"] == "Brauche eine Wettervorhersage."

    def test_multipart_email(self):
        raw = make_multipart_email()
        entry = imap_mail_poll.parse_email(raw)
        assert entry is not None
        assert entry["lat"] == pytest.approx(48.996386)
        assert entry["msg"] == "Brauche eine Wettervorhersage."

    def test_no_coordinates_returns_none(self):
        raw = make_plain_email(body="No location info here.\n")
        entry = imap_mail_poll.parse_email(raw)
        assert entry is None

    def test_no_message_omits_msg_and_type(self):
        body = "View the location or send a reply:\nhttps://inreachlink.com/abc\n\nLat 10.0 Lon 20.0\n"
        raw = make_plain_email(body=body)
        entry = imap_mail_poll.parse_email(raw)
        assert entry is not None
        assert "msg" not in entry


# --- get_text_body tests ---


class TestGetTextBody:
    def test_plain_message(self):
        msg = MIMEText("Hello world", "plain", "utf-8")
        assert imap_mail_poll.get_text_body(msg) == "Hello world"

    def test_multipart_message(self):
        msg = MIMEMultipart("alternative")
        msg.attach(MIMEText("Plain text", "plain", "utf-8"))
        msg.attach(MIMEText("<b>HTML</b>", "html", "utf-8"))
        assert imap_mail_poll.get_text_body(msg) == "Plain text"

    def test_multipart_no_plain(self):
        msg = MIMEMultipart()
        msg.attach(MIMEText("<b>HTML only</b>", "html", "utf-8"))
        assert imap_mail_poll.get_text_body(msg) == ""


# --- load/save positions tests ---


class TestPositionsIO:
    def test_load_missing_file(self, tmp_path):
        path = str(tmp_path / "missing.json")
        with mock.patch.object(imap_mail_poll, "POSITIONS_FILE", path):
            assert imap_mail_poll.load_positions() == []

    def test_load_existing_file(self, tmp_path):
        path = str(tmp_path / "positions.json")
        data = [{"timestamp": "2026-01-01T00:00:00Z", "lat": 1.0, "lon": 2.0}]
        with open(path, "w") as f:
            json.dump(data, f)
        with mock.patch.object(imap_mail_poll, "POSITIONS_FILE", path):
            assert imap_mail_poll.load_positions() == data

    def test_save_and_reload(self, tmp_path):
        path = str(tmp_path / "positions.json")
        data = [{"timestamp": "2026-01-01T00:00:00Z", "lat": 1.0, "lon": 2.0}]
        with mock.patch.object(imap_mail_poll, "POSITIONS_FILE", path):
            imap_mail_poll.save_positions(data)
            assert imap_mail_poll.load_positions() == data
        # Verify trailing newline
        with open(path) as f:
            content = f.read()
        assert content.endswith("\n")


# --- merge / dedup tests ---


class TestMergeDedup:
    def test_new_entries_appended(self, tmp_path):
        path = str(tmp_path / "positions.json")
        existing = [{"timestamp": "2026-01-01T00:00:00Z", "lat": 1.0, "lon": 2.0}]
        with open(path, "w") as f:
            json.dump(existing, f)

        new_entry = {"timestamp": "2026-01-02T00:00:00Z", "lat": 3.0, "lon": 4.0}

        with mock.patch.object(imap_mail_poll, "POSITIONS_FILE", path):
            positions = imap_mail_poll.load_positions()
            existing_timestamps = {p["timestamp"] for p in positions}
            if new_entry["timestamp"] not in existing_timestamps:
                positions.append(new_entry)
            positions.sort(key=lambda p: p["timestamp"])
            imap_mail_poll.save_positions(positions)

            result = imap_mail_poll.load_positions()
        assert len(result) == 2
        assert result[0]["timestamp"] == "2026-01-01T00:00:00Z"
        assert result[1]["timestamp"] == "2026-01-02T00:00:00Z"

    def test_duplicate_not_added(self, tmp_path):
        path = str(tmp_path / "positions.json")
        existing = [{"timestamp": "2026-01-01T00:00:00Z", "lat": 1.0, "lon": 2.0}]
        with open(path, "w") as f:
            json.dump(existing, f)

        duplicate = {"timestamp": "2026-01-01T00:00:00Z", "lat": 99.0, "lon": 99.0}

        with mock.patch.object(imap_mail_poll, "POSITIONS_FILE", path):
            positions = imap_mail_poll.load_positions()
            existing_timestamps = {p["timestamp"] for p in positions}
            if duplicate["timestamp"] not in existing_timestamps:
                positions.append(duplicate)
            imap_mail_poll.save_positions(positions)

            result = imap_mail_poll.load_positions()
        assert len(result) == 1
        assert result[0]["lat"] == 1.0  # original preserved, not overwritten

    def test_existing_entries_not_modified(self, tmp_path):
        path = str(tmp_path / "positions.json")
        existing = [
            {"timestamp": "2026-01-01T00:00:00Z", "lat": 1.0, "lon": 2.0, "msg": "original"},
        ]
        with open(path, "w") as f:
            json.dump(existing, f)

        new_entry = {"timestamp": "2026-01-03T00:00:00Z", "lat": 5.0, "lon": 6.0}

        with mock.patch.object(imap_mail_poll, "POSITIONS_FILE", path):
            positions = imap_mail_poll.load_positions()
            existing_timestamps = {p["timestamp"] for p in positions}
            if new_entry["timestamp"] not in existing_timestamps:
                positions.append(new_entry)
            positions.sort(key=lambda p: p["timestamp"])
            imap_mail_poll.save_positions(positions)

            result = imap_mail_poll.load_positions()
        assert result[0]["msg"] == "original"
        assert len(result) == 2


# --- main integration test ---


class TestMain:
    def test_main_env_missing(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with pytest.raises(SystemExit):
                imap_mail_poll.main()

    def test_main_full_flow(self, tmp_path):
        path = str(tmp_path / "positions.json")
        raw_email = make_plain_email()

        mock_imap = mock.MagicMock()
        mock_imap.search.return_value = ("OK", [b"1 2"])
        mock_imap.fetch.return_value = ("OK", [(b"1", raw_email)])

        with (
            mock.patch.dict(os.environ, {"IMAP_HOST": "h", "IMAP_USER": "u", "IMAP_PASSWORD": "p"}),
            mock.patch.object(imap_mail_poll, "POSITIONS_FILE", path),
            mock.patch.object(imap_mail_poll, "connect", return_value=mock_imap),
        ):
            imap_mail_poll.main()
            result = imap_mail_poll.load_positions()

        assert len(result) == 1
        assert result[0]["lat"] == pytest.approx(48.996386)
        assert result[0]["msg"] == "Brauche eine Wettervorhersage."

    def test_main_idempotent(self, tmp_path):
        path = str(tmp_path / "positions.json")
        raw_email = make_plain_email()

        mock_imap = mock.MagicMock()
        mock_imap.search.return_value = ("OK", [b"1"])
        mock_imap.fetch.return_value = ("OK", [(b"1", raw_email)])

        with (
            mock.patch.dict(os.environ, {"IMAP_HOST": "h", "IMAP_USER": "u", "IMAP_PASSWORD": "p"}),
            mock.patch.object(imap_mail_poll, "POSITIONS_FILE", path),
            mock.patch.object(imap_mail_poll, "connect", return_value=mock_imap),
        ):
            imap_mail_poll.main()
            imap_mail_poll.main()
            result = imap_mail_poll.load_positions()

        assert len(result) == 1  # no duplicate
