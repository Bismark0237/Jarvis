
# ==========================================
# JARVIS V7.12.3 - CONTEXTUAL FIX IT
# ==========================================

import re
import tempfile
from pathlib import Path

from core.voice_fix import VoiceFixController
from core.problem_registry import (
    get_open_problems,
    register_problem,
    get_problem,
    resolve_problem
)


FIX_COMMANDS = {
    "fix it",
    "jarvis fix it",
    "fix dat",
    "repareer het",
    "los het op",
    "jarvis los het op"
}


class ContextualFixController:
    """
    Connect problem memory with voice repair.

    - Reads registered problems.
    - Requires an unambiguous target.
    - Requests explicit permission.
    - Runs only existing approved repair tools.
    - Resolves a problem only after verification.
    """

    def __init__(self, db_path=None, repair_function=None):

        self.db_path = db_path

        self.voice_fix = VoiceFixController(
            repair_function=repair_function
        )

        self.pending_problem_id = None

    def handle(self, text):

        command = " ".join(
            re.sub(r"[^\w\s]", " ", text.lower()).split()
        )

        # -------------------------------------
        # Existing permission conversation
        # -------------------------------------

        if self.voice_fix.pending_program is not None:

            result = self.voice_fix.handle(text)

            problem_id = self.pending_problem_id

            # Only mark resolved after verified success.
            repair = result.get("result")

            if repair is not None and problem_id is not None:

                if repair.get("status") in {
                    "SUCCESS",
                    "ALREADY_RUNNING"
                }:

                    problem = get_problem(
                        problem_id,
                        self.db_path
                    )

                    if (
                        problem is not None
                        and problem["status"] == "OPEN"
                        and problem["program"] == "spotify"
                    ):
                        resolved = resolve_problem(
                            problem_id,
                            self.db_path
                        )

                        if resolved:
                            result["response"] += (
                                " I've also marked the issue "
                                "as resolved."
                            )

            if self.voice_fix.pending_program is None:
                self.pending_problem_id = None

            return result

        # -------------------------------------
        # Contextual "Fix it" request
        # -------------------------------------

        if command in FIX_COMMANDS:

            problems = get_open_problems(self.db_path)

            if not problems:
                return {
                    "handled": True,
                    "response": (
                        "Sir, I have no open problems "
                        "registered at the moment."
                    ),
                    "result": None
                }

            # Never guess when multiple problems exist.
            if len(problems) > 1:
                return {
                    "handled": True,
                    "response": (
                        f"Sir, I found {len(problems)} open "
                        "problems. Please tell me which "
                        "application you want to repair."
                    ),
                    "result": None
                }

            problem = problems[0]

            # Only allow the known Spotify crash repair.
            if not (
                problem["program"] == "spotify"
                and problem["problem_type"] == "APPLICATION_CRASH"
                and problem["proposed_fix"] == "RESTART_APPLICATION"
            ):
                return {
                    "handled": True,
                    "response": (
                        "Sir, I found an open issue, "
                        "but I do not have an approved "
                        "repair for it."
                    ),
                    "result": None
                }

            self.pending_problem_id = problem["id"]

            result = self.voice_fix.handle("fix spotify")

            result["response"] = (
                "Sir, I found your registered Spotify "
                "issue. May I restart Spotify?"
            )

            return result

        # -------------------------------------
        # Existing explicit repair commands
        # -------------------------------------

        result = self.voice_fix.handle(text)

        return result


# ==========================================
# STANDALONE TESTS
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.12.3 - CONTEXTUAL FIX TEST\n")

    with tempfile.TemporaryDirectory() as folder:

        test_db = Path(folder) / "test_problems.db"
        repairs = []

        def fake_repair(program, approved=False):
            repairs.append((program, approved))

            return {
                "status": "SUCCESS",
                "message": "Simulated successful restart."
            }

        controller = ContextualFixController(
            db_path=test_db,
            repair_function=fake_repair
        )

        # Test 1: No problems recorded.
        result = controller.handle("Jarvis, fix it")

        assert result["handled"] is True
        assert repairs == []

        print("TEST 1: PASS - No problem handled safely")

        # Register a simulated Spotify crash.
        problem_id = register_problem(
            program="spotify",
            problem_type="APPLICATION_CRASH",
            description="Simulated crash event.",
            proposed_fix="RESTART_APPLICATION",
            db_path=test_db
        )

        # Test 2: Contextual reference recognized.
        result = controller.handle("Jarvis, fix it")

        assert result["handled"] is True
        assert controller.pending_problem_id == problem_id
        assert repairs == []

        print("TEST 2: PASS - Problem identified")

        # Test 3: User grants permission.
        result = controller.handle("Yes, fix it")

        assert result["result"]["status"] == "SUCCESS"
        assert repairs == [("spotify", True)]

        print("TEST 3: PASS - Approved repair performed")

        # Test 4: Issue marked resolved.
        problem = get_problem(problem_id, test_db)

        assert problem["status"] == "RESOLVED"

        print("TEST 4: PASS - Problem resolved")

        # Test 5: Multiple problems must not be guessed.
        register_problem(
            "spotify",
            "APPLICATION_CRASH",
            "Another Spotify crash.",
            "RESTART_APPLICATION",
            test_db
        )

        register_problem(
            "test_worker",
            "PROCESS_STOPPED",
            "Worker stopped.",
            db_path=test_db
        )

        result = controller.handle("Fix it")

        assert "which" in result["response"].lower()
        assert len(repairs) == 1

        print("TEST 5: PASS - Ambiguity blocked")

        # Test 6: Existing explicit repairs still work.
        result = controller.handle("Fix Spotify")

        assert result["handled"] is True
        assert result["result"] is None

        print("TEST 6: PASS - Existing repair preserved")

        # Test 7: Refusing approval changes nothing.
        result = controller.handle("No")

        assert "cancelled" in result["response"].lower()
        assert len(repairs) == 1

        print("TEST 7: PASS - Cancellation preserved")

    print("\nCONTEXTUAL FIX RESULT: 7/7 tests passed")
