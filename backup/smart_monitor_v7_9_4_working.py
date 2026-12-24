
# ==========================================
# JARVIS V7.9.3 - SMART MONITOR
# ==========================================

from core.system_monitor import (
    get_monitored_programs_status
)


class SmartMonitor:
    """
    Monitor programs that are expected to run.

    A missing program must fail multiple checks
    before an alert is generated.

    Does not assume every stop is a crash.
    """

    def __init__(
        self,
        expected_programs=None,
        status_provider=None,
        failure_threshold=2
    ):

        if type(failure_threshold) is not int or failure_threshold < 1:
            raise ValueError("Invalid failure threshold")

        self.expected_programs = dict(expected_programs or {})

        self.status_provider = (
            status_provider
            if status_provider is not None
            else get_monitored_programs_status
        )

        self.failure_threshold = failure_threshold

        self.missing_counts = {}
        self.alerted_programs = set()

    def set_expected(self, program, expected):
        """
        Enable or disable monitoring for a program.
        """

        self.expected_programs[program] = bool(expected)
        self.missing_counts[program] = 0

        if not expected:
            self.alerted_programs.discard(program)

    def check(self):
        """
        Return new alerts or recovery events.
        """

        status = self.status_provider()
        events = []

        for program, expected in self.expected_programs.items():

            if not expected:
                continue

            info = status.get(program)

            if info is None:
                # The status provider does not know
                # about this program.
                continue

            running = info.get("running")

            display_name = info.get(
                "display_name",
                program
            )

            if running is None:
                # Unknown is not proof of failure.
                continue

            if running is True:

                self.missing_counts[program] = 0

                if program in self.alerted_programs:

                    events.append({
                        "event": "RECOVERED",
                        "program": program,
                        "display_name": display_name
                    })

                    self.alerted_programs.remove(program)

                continue

            # Program is not running.
            count = self.missing_counts.get(program, 0) + 1
            self.missing_counts[program] = count

            if (
                count >= self.failure_threshold
                and program not in self.alerted_programs
            ):

                events.append({
                    "event": "EXPECTED_PROCESS_MISSING",
                    "program": program,
                    "display_name": display_name,
                    "failed_checks": count
                })

                self.alerted_programs.add(program)

        return events


# ==========================================
# STANDALONE TESTS
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.9.3 - SMART MONITOR TEST\n")

    current_state = {
        "spotify": False,
        "test_worker": True
    }

    def fake_status_provider():

        return {
            "spotify": {
                "display_name": "Spotify",
                "running": current_state["spotify"]
            },
            "test_worker": {
                "display_name": "Test Worker",
                "running": current_state["test_worker"]
            }
        }

    monitor = SmartMonitor(
        expected_programs={
            "spotify": False,
            "test_worker": True
        },
        status_provider=fake_status_provider,
        failure_threshold=2
    )

    # Test 1: Spotify is not monitored.
    assert monitor.check() == []
    print("TEST 1: PASS - Optional app ignored")

    # Test 2: First failed check.
    current_state["test_worker"] = False

    assert monitor.check() == []
    print("TEST 2: PASS - No premature alert")

    # Test 3: Second failed check.
    events = monitor.check()

    assert len(events) == 1
    assert events[0]["event"] == "EXPECTED_PROCESS_MISSING"

    print("TEST 3: PASS - Missing process detected")

    # Test 4: Don't spam the same warning.
    assert monitor.check() == []
    print("TEST 4: PASS - Repeated alert suppressed")

    # Test 5: Recovery detection.
    current_state["test_worker"] = True

    events = monitor.check()

    assert len(events) == 1
    assert events[0]["event"] == "RECOVERED"

    print("TEST 5: PASS - Recovery detected")

    # Test 6: Disable monitoring.
    monitor.set_expected("test_worker", False)
    current_state["test_worker"] = False

    assert monitor.check() == []
    assert monitor.check() == []

    print("TEST 6: PASS - Monitoring disabled")

    # Test 7: Re-enable monitoring.
    monitor.set_expected("test_worker", True)

    assert monitor.check() == []

    events = monitor.check()

    assert len(events) == 1
    assert events[0]["event"] == "EXPECTED_PROCESS_MISSING"

    print("TEST 7: PASS - Monitoring re-enabled")

    print("\nSMART MONITOR RESULT: 7/7 tests passed")
