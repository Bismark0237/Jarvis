
# ==========================================
# JARVIS V7.14 - APPLICATION CONTROL
# ==========================================

import os
import time
import ctypes
import subprocess
from pathlib import Path

import psutil


LOCAL = Path(os.environ.get("LOCALAPPDATA", ""))
PROGRAM_FILES = Path(os.environ.get("PROGRAMFILES", ""))
PROGRAM_FILES_X86 = Path(
    os.environ.get("PROGRAMFILES(X86)", "")
)


APPLICATIONS = {

    "edge": {
    "process": "msedge.exe",
    "paths": [
        PROGRAM_FILES_X86 / "Microsoft/Edge/Application/msedge.exe",
        PROGRAM_FILES / "Microsoft/Edge/Application/msedge.exe",
        LOCAL / "Microsoft/Edge/Application/msedge.exe",
    ],
    "command": "msedge",
    },
    "chrome": {
        "process": "chrome.exe",
        "paths": [
            PROGRAM_FILES / "Google/Chrome/Application/chrome.exe",
            PROGRAM_FILES_X86 / "Google/Chrome/Application/chrome.exe",
            LOCAL / "Google/Chrome/Application/chrome.exe",
        ],
        "command": "chrome",
    },
    "discord": {
        "process": "discord.exe",
        "paths": [
            LOCAL / "Discord/Update.exe",
        ],
        "command": None,
    },
    "vscode": {
        "process": "code.exe",
        "paths": [
            LOCAL / "Programs/Microsoft VS Code/Code.exe",
            PROGRAM_FILES / "Microsoft VS Code/Code.exe",
        ],
        "command": "code",
    },
}


def normalize_app(name):
    if not isinstance(name, str):
        return None

    aliases = {
        "chrome": "chrome",
        "google chrome": "chrome",
        "discord": "discord",
        "vscode": "vscode",
        "vs code": "vscode",
        "visual studio code": "vscode",
        "edge": "edge",
        "microsoft edge": "edge",
        "edge browser": "edge",
    }

    return aliases.get(name.strip().lower())


def is_app_running(name):


    app = normalize_app(name)

    if app is None:
        return False

    expected = APPLICATIONS[app]["process"]

    for proc in psutil.process_iter(["name"]):
        try:
            if (proc.info["name"] or "").lower() == expected:
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    return False

def is_app_window_open(name):
    """
    Check whether an approved application has
    a visible Windows window.

    Does not change or close processes.
    """

    app = normalize_app(name)

    if app is None:
        return False

    expected = APPLICATIONS[app]["process"].lower()
    user32 = ctypes.windll.user32
    found = []

    callback_type = ctypes.WINFUNCTYPE(
        ctypes.c_bool,
        ctypes.c_void_p,
        ctypes.c_void_p
    )

    def callback(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True

        # Ignore windows without a title.
        if user32.GetWindowTextLengthW(hwnd) == 0:
            return True

        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(
            hwnd,
            ctypes.byref(pid)
        )

        try:
            process = psutil.Process(pid.value)

            if process.name().lower() == expected:
                found.append(hwnd)

        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied
        ):
            pass

        return True

    win_callback = callback_type(callback)
    user32.EnumWindows(win_callback, 0)

    return bool(found)

def activate_app_window(name):
    """Restore and activate an existing application window."""

    app = normalize_app(name)

    if app is None:
        return False

    expected = APPLICATIONS[app]["process"].lower()
    user32 = ctypes.windll.user32

    SW_RESTORE = 9
    windows = []

    callback_type = ctypes.WINFUNCTYPE(
        ctypes.c_bool,
        ctypes.c_void_p,
        ctypes.c_void_p
    )

    def callback(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True

        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(
            hwnd,
            ctypes.byref(pid)
        )

        try:
            process = psutil.Process(pid.value)

            if process.name().lower() == expected:
                windows.append(hwnd)

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

        return True

    win_callback = callback_type(callback)
    user32.EnumWindows(win_callback, 0)

    if not windows:
        return False

    hwnd = windows[0]

    user32.ShowWindow(hwnd, SW_RESTORE)
    user32.SetForegroundWindow(hwnd)

    return bool(user32.IsWindowVisible(hwnd))


def open_application(name, launcher=None, checker=None):
    """Open only an approved application."""

    app = normalize_app(name)

    if app is None:
        return {
            "status": "UNSUPPORTED",
            "message": "Application is not approved.",
        }

    checker = checker or is_app_window_open

    if checker(app):
        return {
            "status": "ALREADY_RUNNING",
            "message": f"{app} is already running.",
        }
    # Discord may already be running in the background.
     # ==========================================
    # DISCORD - REOPEN OR RESTORE
    # ==========================================

    if app == "discord" and launcher is None:

        if is_app_running("discord"):

            # Try to restore an existing window first.
            if activate_app_window("discord"):
                return {
                    "status": "ALREADY_RUNNING",
                    "message": "Discord window restored."
                }

            # Discord may be running in the system tray.
            # Ask the existing instance to show its window.
            print(
                "[DISCORD] Background process detected. "
                "Requesting window activation..."
            )

            updater = LOCAL / "Discord" / "Update.exe"

            if updater.is_file():
                try:
                    subprocess.Popen(
                        [
                            str(updater),
                            "--processStart",
                            "Discord.exe"
                        ],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL
                    )

                    for _ in range(20):
                        time.sleep(0.5)

                        if is_app_window_open("discord"):
                            return {
                                "status": "SUCCESS",
                                "message": "Discord window reopened."
                            }

                except OSError as error:
                    print(f"[DISCORD] Activation error: {error}")

            return {
                "status": "UNVERIFIED",
                "message": (
                    "Discord is running in the background, "
                    "but its window could not be reopened."
                )
            }
        
    config = APPLICATIONS[app]

    try:
        if launcher is not None:
            launcher(app)

        elif app == "discord":

    # Find installed Discord versions.
            discord_folder = LOCAL / "Discord"

            executables = list(
                discord_folder.glob("app-*/Discord.exe")
            )

            if executables:
                # Most recently modified Discord executable.
                executable = max(
                    executables,
                    key=lambda path: path.stat().st_mtime
                )

                print(
                    f"[DISCORD] Starting directly: {executable}"
                )

                subprocess.Popen([str(executable)])

            else:
        # Fallback to the existing updater method.
                updater = discord_folder / "Update.exe"

                if not updater.is_file():
                    return {
                        "status": "NOT_FOUND",
                        "message": "Discord installation not found."
                    }

                print("[DISCORD] Starting via updater")

                subprocess.Popen([
                    str(updater),
                    "--processStart",
                    "Discord.exe"
                ])

        else:
            executable = next(
                (p for p in config["paths"] if p.is_file()),
                None
            )

            if executable:
                subprocess.Popen([str(executable)])
            else:
                subprocess.Popen([config["command"]])

    except (OSError, ValueError) as error:
        return {
            "status": "FAILED",
            "message": str(error),
        }

    # Wait briefly for the process to appear.
    # Give applications enough time to display a window.
    # Wait for the application window to become visible.
    max_wait = 20 if app == "discord" else 10
    interval = 0.5

    for attempt in range(int(max_wait / interval)):

        if checker(app):
            return {
                "status": "SUCCESS",
                "message": f"{app} window is now open."
            }

        if launcher is None:
            time.sleep(interval)

    # Final check before reporting an unverified launch.
    if checker(app):
        return {
            "status": "SUCCESS",
            "message": f"{app} window is now open."
        }

    return {
        "status": "UNVERIFIED",
        "message": (
            f"{app} launch was requested, "
            "but no visible window was confirmed."
        )
    }
def request_window_close(app):
    """
    Request a graceful close of visible application windows.
    Never force-kill processes.

    Returns True if at least one matching window was found.
    """

    expected = APPLICATIONS[app]["process"]
    user32 = ctypes.windll.user32

    WM_CLOSE = 0x0010
    found = []

    callback_type = ctypes.WINFUNCTYPE(
        ctypes.c_bool,
        ctypes.c_void_p,
        ctypes.c_void_p
    )

    def enum_callback(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True

        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(
            hwnd, ctypes.byref(pid)
        )

        try:
            proc = psutil.Process(pid.value)

            if proc.name().lower() == expected:
                found.append(hwnd)

        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied
        ):
            pass

        return True

    callback = callback_type(enum_callback)
    user32.EnumWindows(callback, 0)

    for hwnd in found:
        user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)

    return len(found) > 0


def close_application(
    name,
    approved=False,
    checker=None,
    closer=None
):
    """Close an application only with explicit approval."""

    app = normalize_app(name)

    if app is None:
        return {
            "status": "UNSUPPORTED",
            "message": "Application is not approved.",
        }

    if approved is not True:
        return {
            "status": "APPROVAL_REQUIRED",
            "message": f"May I close {app}?",
        }

    closer = closer or request_window_close

    if not checker(app):
        return {
            "status": "ALREADY_CLOSED",
            "message": f"{app} is not running.",
        }

    try:
        close_requested = closer(app)

        if not close_requested:
            return {
                "status": "UNVERIFIED",
                "message": (
                    f"No visible {app} window was found. "
                    "Nothing was force-closed."
                ),
            }

        # An app may stay open because of a save prompt.
        for _ in range(5):
            if not checker(app):
                return {
                    "status": "SUCCESS",
                    "message": f"{app} has closed.",
                }

            if closer is request_window_close:
                time.sleep(0.4)

        return {
            "status": "UNVERIFIED",
            "message": (
                f"{app} may still be running. "
                "Check for unsaved work or open windows."
            ),
        }

    except Exception as error:
        return {
            "status": "FAILED",
            "message": str(error),
        }


# ==========================================
# SAFE STANDALONE TESTS
# ==========================================

def run_tests():
    print("\nJARVIS V7.14 - APPLICATION CONTROL TEST\n")

    launched = []

    def fake_launcher(app):
        launched.append(app)

    result = open_application(
        "Chrome",
        launcher=fake_launcher,
        checker=lambda app: True
    )
    assert result["status"] == "ALREADY_RUNNING"
    print("TEST 1: PASS - Running app recognized")

    result = open_application(
        "Discord",
        launcher=fake_launcher,
        checker=lambda app: False
    )
    assert result["status"] == "UNVERIFIED"
    assert launched == ["discord"]
    print("TEST 2: PASS - Launch without false success")

    result = open_application("unknown")
    assert result["status"] == "UNSUPPORTED"
    print("TEST 3: PASS - Unknown app blocked")

    result = close_application(
        "Chrome",
        approved=False,
        checker=lambda app: True
    )
    assert result["status"] == "APPROVAL_REQUIRED"
    print("TEST 4: PASS - Approval required")

    state = {"running": True}

    def fake_close(app):
        state["running"] = False
        return True

    result = close_application(
        "VS Code",
        approved=True,
        checker=lambda app: state["running"],
        closer=fake_close
    )
    assert result["status"] == "SUCCESS"
    print("TEST 5: PASS - Approved close verified")

    result = close_application(
        "Discord",
        approved=True,
        checker=lambda app: False,
        closer=fake_close
    )
    assert result["status"] == "ALREADY_CLOSED"
    print("TEST 6: PASS - Already closed detected")

    result = close_application(
        "Chrome",
        approved=True,
        checker=lambda app: True,
        closer=lambda app: False
    )
    assert result["status"] == "UNVERIFIED"
    print("TEST 7: PASS - No force-close")

    assert normalize_app("Visual Studio Code") == "vscode"
    print("TEST 8: PASS - Application aliases")

    print("\nAPPLICATION CONTROL RESULT: 8/8 tests passed")


if __name__ == "__main__":
    run_tests()
