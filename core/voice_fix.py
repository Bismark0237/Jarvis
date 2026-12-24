
# ==========================================
# JARVIS V7.9.9 - VOICE FIX CONTROLLER
# ==========================================

import re
import time

from core.fix_agent import repair_application


APPROVAL_TIMEOUT = 60


class VoiceFixController:

    def __init__(self, repair_function=None):
        self.repair_function = (
            repair_function or repair_application
        )

        self.pending_program = None
        self.pending_since = None

    def clear_pending(self):
        self.pending_program = None
        self.pending_since = None

    def handle(self, text):
        """
        Returns:
            handled: whether this is a repair conversation
            response: text for Jarvis to speak
            result: repair result, if executed
        """

        command = re.sub(
            r"[^\w\s]",
            " ",
            text.lower()
        )

        command = " ".join(command.split())

        # Expire old approval requests.
        if self.pending_since is not None:
            if time.monotonic() - self.pending_since > APPROVAL_TIMEOUT:
                self.clear_pending()

        approvals = {
            "yes", "yes fix it", "yes do it",
            "ja", "ja doe maar", "ja fix het",
            "doe maar", "akkoord"
        }

        refusals = {
            "no", "no cancel", "cancel",
            "nee", "nee laat maar",
            "annuleren", "laat maar"
        }

        # A pending repair takes priority.
        if self.pending_program is not None:

            if command in approvals:
                program = self.pending_program
                self.clear_pending()

                result = self.repair_function(
                    program,
                    approved=True
                )

                status = result.get("status")

                if status == "SUCCESS":
                    response = (
                        f"Sir, {program} is running again."
                    )

                elif status == "ALREADY_RUNNING":
                    response = (
                        f"Sir, {program} is already running."
                    )

                else:
                    response = (
                        f"Sir, I could not verify the repair. "
                        f"Status: {status}."
                    )

                return {
                    "handled": True,
                    "response": response,
                    "result": result
                }

            if command in refusals:
                self.clear_pending()

                return {
                    "handled": True,
                    "response": "Understood, sir. Repair cancelled.",
                    "result": None
                }

            # Explicit unrelated request cancels the pending
            # repair to prevent accidental later approval.
            self.clear_pending()

        spotify_requests = {
            "fix spotify",
            "repair spotify",
            "restart spotify",
            "fix mijn spotify",
            "repareer spotify",
            "herstart spotify",
            "jarvis fix spotify",
            "jarvis repair spotify",
            "jarvis herstart spotify"
        }

        if command in spotify_requests:

            self.pending_program = "spotify"
            self.pending_since = time.monotonic()

            return {
                "handled": True,
                "response": (
                    "Sir, I can restart Spotify. "
                    "Do I have your permission?"
                ),
                "result": None
            }

        return {
            "handled": False,
            "response": None,
            "result": None
        }


# ==========================================
# STANDALONE TESTS
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.9.9 - VOICE FIX TEST\n")

    repairs = []

    def fake_repair(program, approved=False):
        repairs.append((program, approved))
        return {
            "status": "SUCCESS",
            "message": "Simulated restart."
        }

    controller = VoiceFixController(fake_repair)

    result = controller.handle("Fix Spotify")

    assert result["handled"] is True
    assert controller.pending_program == "spotify"
    assert repairs == []
    print("TEST 1: PASS - Permission requested")

    result = controller.handle("Yes, fix it")

    assert result["result"]["status"] == "SUCCESS"
    assert repairs == [("spotify", True)]
    print("TEST 2: PASS - Approved repair executed")

    controller.handle("Herstart Spotify")
    result = controller.handle("Nee")

    assert "cancelled" in result["response"].lower()
    assert len(repairs) == 1
    print("TEST 3: PASS - Cancellation works")

    result = controller.handle("Play music")

    assert result["handled"] is False
    print("TEST 4: PASS - Normal commands ignored")

    result = controller.handle("Fix it")

    assert result["handled"] is False
    assert len(repairs) == 1
    print("TEST 5: PASS - Ambiguous repair blocked")

    print("\nVOICE FIX RESULT: 5/5 tests passed")
