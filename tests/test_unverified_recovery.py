
import tempfile
from pathlib import Path

from core.contextual_fix import ContextualFixController
from core.problem_registry import (
    register_problem,
    get_problem
)


def fake_repair(program, approved=False):
    return {
        "status": "SUCCESS",
        "message": "Simulated restart."
    }


def run_test():
    print("\nJARVIS - UNVERIFIED RECOVERY TEST\n")

    with tempfile.TemporaryDirectory() as folder:
        db = Path(folder) / "problems.db"

        problem_id = register_problem(
            program="spotify",
            problem_type="APPLICATION_CRASH",
            description="Test crash.",
            proposed_fix="RESTART_APPLICATION",
            db_path=db
        )

        controller = ContextualFixController(
            db_path=db,
            repair_function=fake_repair,
            recovery_verifier=lambda program: {
                "status": "UNVERIFIED"
            }
        )

        request = controller.handle("Fix it")

        assert request["handled"] is True
        print("TEST 1: PASS - Problem recognized")

        approval = controller.handle("Yes")

        assert approval["result"]["status"] == "SUCCESS"
        print("TEST 2: PASS - Repair executed")

        problem = get_problem(problem_id, db)
        print("[DEBUG] Problem after repair:", problem)

        assert problem["status"] == "OPEN"
        print("TEST 3: PASS - Problem remains open")

        assert "remains open" in approval["response"].lower()
        print("TEST 4: PASS - Correct response")

    print("\nUNVERIFIED RECOVERY RESULT: 4/4 tests passed")


if __name__ == "__main__":
    run_test()
