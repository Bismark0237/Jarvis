
# ==========================================
# JARVIS V7.9.5 - WINDOWS CRASH DETECTOR
# ==========================================

import argparse
import json
import os
import subprocess
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone


# Windows Application Error, Event ID 1000
POWERSHELL_SCRIPT = r"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$start = (Get-Date).AddMinutes(-15)

try {
    $events = @(
        Get-WinEvent -FilterHashtable @{
            LogName = 'Application'
            Id = 1000
            StartTime = $start
        } -MaxEvents 100 -ErrorAction Stop
    )
}
catch {
    if ($_.FullyQualifiedErrorId -like '*NoMatchingEventsFound*') {
        $events = @()
    }
    else {
        throw
    }
}

$results = @(
    foreach ($event in $events) {
        [pscustomobject]@{
            record_id = $event.RecordId
            xml = $event.ToXml()
        }
    }
)

ConvertTo-Json -InputObject $results -Compress -Depth 4
"""


def read_windows_crash_events():
    """
    Read recent Windows Application Error events.

    Read-only: no processes or settings are changed.
    """

    if os.name != "nt":
        raise RuntimeError("Windows is required.")

    result = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            POWERSHELL_SCRIPT
        ],
        capture_output=True,
        text=True,
        encoding="utf-8-sig",
        errors="replace",
        timeout=30
    )

    if result.returncode != 0:
        raise RuntimeError(
            result.stderr.strip()
            or "Could not read Windows events."
        )

    data = json.loads(result.stdout.strip() or "[]")

    if not isinstance(data, list):
        raise ValueError("Unexpected Windows event response.")

    return data


def parse_crash_event(event):
    """
    Extract application name and timestamp from
    Windows event XML.
    """

    root = ET.fromstring(event["xml"])

    event_data = root.findall(".//{*}EventData/{*}Data")

    values = [
        (item.text or "").strip()
        for item in event_data
    ]

    named_values = {
        item.attrib.get("Name", ""): (item.text or "").strip()
        for item in event_data
        if item.attrib.get("Name")
    }

    app_name = (
        named_values.get("AppName")
        or named_values.get("FaultingApplicationName")
        or (values[0] if values else "")
    )

    time_element = root.find(".//{*}TimeCreated")

    if time_element is None:
        raise ValueError("Event timestamp missing.")

    timestamp = time_element.attrib.get("SystemTime", "")

    event_time = datetime.fromisoformat(
        timestamp.replace("Z", "+00:00")
    )

    if event_time.tzinfo is None:
        raise ValueError("Event timestamp has no timezone.")

    return {
        "record_id": event.get("record_id"),
        "application": app_name,
        "time": event_time.astimezone(timezone.utc),
        "event_id": 1000
    }


def check_application_crash(
    application="Spotify.exe",
    stopped_at=None,
    window_seconds=120,
    events=None
):
    """
    Check for matching crash evidence.

    stopped_at: time when the monitored process stopped.
    If omitted, check recent events near the current time.

    Returns CRASH_EVIDENCE or NO_CRASH_EVIDENCE.

    No evidence does not prove a normal shutdown.
    """

    if stopped_at is None:
        stopped_at = datetime.now(timezone.utc)

    if stopped_at.tzinfo is None:
        raise ValueError("stopped_at must include timezone.")

    stopped_at = stopped_at.astimezone(timezone.utc)

    if events is None:
        events = read_windows_crash_events()

    matches = []

    for event in events:
        try:
            parsed = parse_crash_event(event)
        except (ValueError, KeyError, TypeError, ET.ParseError):
            continue

        if parsed["application"].lower() != application.lower():
            continue

        difference = abs(
            (parsed["time"] - stopped_at).total_seconds()
        )

        if difference <= window_seconds:
            matches.append(parsed)

    if matches:
        latest = max(
            matches,
            key=lambda item: item["time"]
        )

        return {
            "status": "CRASH_EVIDENCE",
            "application": application,
            "event_id": 1000,
            "record_id": latest["record_id"],
            "timestamp": latest["time"].isoformat()
        }

    return {
        "status": "NO_CRASH_EVIDENCE",
        "application": application,
        "event_id": None,
        "record_id": None,
        "timestamp": None
    }


# ==========================================
# STANDALONE TESTS
# ==========================================

def make_test_event(app_name, when):
    timestamp = when.isoformat().replace("+00:00", "Z")

    xml = f"""
    <Event>
        <System>
            <TimeCreated SystemTime="{timestamp}" />
        </System>
        <EventData>
            <Data>{app_name}</Data>
            <Data>unknown.dll</Data>
        </EventData>
    </Event>
    """

    return {
        "record_id": 123,
        "xml": xml
    }


def run_tests():
    print("\nJARVIS V7.9.5 - CRASH DETECTOR TEST\n")

    now = datetime.now(timezone.utc)

    spotify_crash = make_test_event(
        "Spotify.exe",
        now - timedelta(seconds=20)
    )

    result = check_application_crash(
        "Spotify.exe",
        stopped_at=now,
        events=[spotify_crash]
    )

    assert result["status"] == "CRASH_EVIDENCE"
    print("TEST 1: PASS - Spotify crash evidence detected")

    result = check_application_crash(
        "Spotify.exe",
        stopped_at=now,
        events=[]
    )

    assert result["status"] == "NO_CRASH_EVIDENCE"
    print("TEST 2: PASS - No event, no crash claim")

    other_app = make_test_event(
        "OtherApp.exe",
        now
    )

    result = check_application_crash(
        "Spotify.exe",
        stopped_at=now,
        events=[other_app]
    )

    assert result["status"] == "NO_CRASH_EVIDENCE"
    print("TEST 3: PASS - Other application ignored")

    old_crash = make_test_event(
        "Spotify.exe",
        now - timedelta(minutes=10)
    )

    result = check_application_crash(
        "Spotify.exe",
        stopped_at=now,
        events=[old_crash]
    )

    assert result["status"] == "NO_CRASH_EVIDENCE"
    print("TEST 4: PASS - Old crash event ignored")

    print("\nCRASH DETECTOR RESULT: 4/4 tests passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--live",
        action="store_true",
        help="Read real recent Windows crash events"
    )

    args = parser.parse_args()

    run_tests()

    if args.live:
        print("\nREAL WINDOWS CRASH CHECK:\n")

        try:
            result = check_application_crash("Spotify.exe")
            print(json.dumps(result, indent=2))
        except Exception as error:
            print(f"[CRASH DETECTOR ERROR] {error}")
