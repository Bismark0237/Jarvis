
# ==========================================
# JARVIS V7.9.1 - SYSTEM MONITOR
# ==========================================

import psutil


# Programs we want to monitor.
# We start with Spotify for safe testing.
MONITORED_PROGRAMS = {
    "spotify": {
        "process_names": ["Spotify.exe"],
        "display_name": "Spotify"
    }
}


def is_program_running(process_names):
    """
    Check whether any process in the list
    is currently running.
    """

    names = {
        name.lower()
        for name in process_names
    }

    try:
        for process in psutil.process_iter(["name"]):

            try:
                process_name = (
                    process.info.get("name") or ""
                ).lower()

                if process_name in names:
                    return True

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess
            ):
                continue

    except Exception as error:
        print(f"[MONITOR ERROR] {error}")
        return None

    return False


def get_monitored_programs_status():
    """
    Return current status for monitored programs.
    """

    results = {}

    for key, config in MONITORED_PROGRAMS.items():

        running = is_program_running(
            config["process_names"]
        )

        results[key] = {
            "display_name": config["display_name"],
            "running": running
        }

    return results


class SystemMonitor:
    """
    Monitor program state transitions.

    Detect:
    - STARTED
    - STOPPED

    The first check establishes a baseline.
    It does not generate alerts.
    """

    def __init__(self, status_provider=None):

        self.previous_status = {}

        self.status_provider = (
            status_provider
            if status_provider is not None
            else get_monitored_programs_status
        )

    def check(self):

        current_status = self.status_provider()
        events = []

        for key, info in current_status.items():

            running = info.get("running")
            display_name = info.get(
                "display_name",
                key
            )

            if running is None:
                continue

            if key not in self.previous_status:

                # First observation: establish baseline.
                self.previous_status[key] = running
                continue

            previous = self.previous_status[key]

            if previous is True and running is False:

                events.append({
                    "event": "STOPPED",
                    "program": key,
                    "display_name": display_name
                })

            elif previous is False and running is True:

                events.append({
                    "event": "STARTED",
                    "program": key,
                    "display_name": display_name
                })

            self.previous_status[key] = running

        return events


# ==========================================
# STANDALONE TESTS
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.9.1 - SYSTEM MONITOR\n")

    # Simulated process states.
    # No programs are actually stopped.

    simulated_states = [
        False,
        True,
        True,
        False,
        False
    ]

    def fake_status_provider():

        running = simulated_states.pop(0)

        return {
            "spotify": {
                "display_name": "Spotify",
                "running": running
            }
        }

    monitor = SystemMonitor(
        status_provider=fake_status_provider
    )

    assert monitor.check() == []
    print("TEST 1: PASS - Baseline established")

    events = monitor.check()
    assert len(events) == 1
    assert events[0]["event"] == "STARTED"
    print("TEST 2: PASS - Program started")

    assert monitor.check() == []
    print("TEST 3: PASS - No duplicate event")

    events = monitor.check()
    assert len(events) == 1
    assert events[0]["event"] == "STOPPED"
    print("TEST 4: PASS - Program stopped")

    assert monitor.check() == []
    print("TEST 5: PASS - No repeated stop event")

    print("\nMONITOR RESULT: 5/5 tests passed")

    print("\nCURRENT REAL PROGRAM STATUS:")

    for name, info in get_monitored_programs_status().items():
        print(
            f"{info['display_name']}: "
            f"{'RUNNING' if info['running'] is True else 'STOPPED' if info['running'] is False else 'UNKNOWN'}"
        )

