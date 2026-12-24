
# ==========================================
# JARVIS - SIMULATED CRASH TEST
# ==========================================

from core.diagnostic_engine import (
    diagnose_application,
    format_diagnosis
)

from notifications.notification_manager import (
    create_notification
)

from notifications.notification_dispatcher import (
    dispatch_notifications
)


def simulated_crash(**kwargs):
    return {
        "status": "CRASH_EVIDENCE",
        "event_id": 1000,
        "record_id": 99999
    }


print("\n[JARVIS TEST] Simulating Spotify crash...\n")

# Spotify itself is NOT touched.
report = diagnose_application(
    "spotify",
    process_checker=lambda names: False,
    crash_checker=simulated_crash
)

assert report["status"] == "CRASH_DETECTED"

print("[DIAGNOSIS]")
print(format_diagnosis(report))

print("\n[JARVIS] Preparing test notification...")

notification = create_notification(
    event_type="CRASH_SIMULATION_TEST",
    title="JARVIS - TEST: Spotify Crash",
    message=(
        "SIMULATION ONLY. "
        "Spotify crash detected. "
        "Diagnosis complete. "
        "Proposed fix: restart Spotify."
    ),
    priority="HIGH",
    dedupe_key="spotify_crash_simulation_test",
    cooldown_seconds=0
)

print("[NOTIFICATION]", notification)

if notification["created"]:
    result = dispatch_notifications()
    print("[DISPATCH]", result)
else:
    print("[TEST] Notification was not created.")

print("\n[JARVIS TEST] Simulation complete.")
