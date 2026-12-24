
# ==========================================
# JARVIS V7.14.3 - WINDOW MANAGEMENT
# ==========================================

import ctypes
from ctypes import wintypes

import psutil

from actions.application_control import normalize_app, APPLICATIONS


SW_MINIMIZE = 6
SW_MAXIMIZE = 3
SW_RESTORE = 9

SUPPORTED_OPERATIONS = {
    "activate",
    "minimize",
    "maximize"
}


def find_app_windows(app):
    """Find visible top-level windows for an approved app."""

    app = normalize_app(app)

    if app is None:
        return []

    expected = APPLICATIONS[app]["process"].lower()
    user32 = ctypes.windll.user32

    windows = []

    callback_type = ctypes.WINFUNCTYPE(
        ctypes.c_bool,
        wintypes.HWND,
        wintypes.LPARAM
    )

    def callback(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True

        if user32.GetWindowTextLengthW(hwnd) == 0:
            return True

        pid = wintypes.DWORD()

        user32.GetWindowThreadProcessId(
            hwnd,
            ctypes.byref(pid)
        )

        try:
            process = psutil.Process(pid.value)

            if process.name().lower() == expected:
                windows.append(hwnd)

        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied,
            psutil.ZombieProcess
        ):
            pass

        return True

    callback_ref = callback_type(callback)
    user32.EnumWindows(callback_ref, 0)

    return windows


def control_window(
    app,
    operation,
    window_finder=None,
    window_api=None
):
    """
    Safely control an approved application window.

    Supported:
    - activate
    - minimize
    - maximize

    No process termination.
    No file modification.
    """

    app = normalize_app(app)

    if app is None:
        return {
            "status": "UNSUPPORTED",
            "message": "Application is not approved."
        }

    if operation not in SUPPORTED_OPERATIONS:
        return {
            "status": "UNSUPPORTED",
            "message": "Window operation is not supported."
        }

    finder = window_finder or find_app_windows

    try:
        windows = finder(app)

        if not windows:
            return {
                "status": "NOT_FOUND",
                "message": f"No {app} window was found."
            }

        hwnd = windows[0]

        user32 = (
            window_api
            if window_api is not None
            else ctypes.windll.user32
        )

        # ----------------------------------
        # ACTIVATE
        # ----------------------------------

        if operation == "activate":

            if user32.IsIconic(hwnd):
                user32.ShowWindow(hwnd, SW_RESTORE)

            user32.SetForegroundWindow(hwnd)

            if user32.GetForegroundWindow() == hwnd:
                return {
                    "status": "SUCCESS",
                    "message": f"{app} is now in the foreground."
                }

            return {
                "status": "UNVERIFIED",
                "message": (
                    f"Windows did not confirm that {app} "
                    "received foreground focus."
                )
            }

        # ----------------------------------
        # MINIMIZE
        # ----------------------------------

        if operation == "minimize":

            user32.ShowWindow(hwnd, SW_MINIMIZE)

            if user32.IsIconic(hwnd):
                return {
                    "status": "SUCCESS",
                    "message": f"{app} was minimized."
                }

            return {
                "status": "UNVERIFIED",
                "message": f"{app} minimize not confirmed."
            }

        # ----------------------------------
        # MAXIMIZE
        # ----------------------------------

        if operation == "maximize":

            user32.ShowWindow(hwnd, SW_MAXIMIZE)

            if user32.IsZoomed(hwnd):
                return {
                    "status": "SUCCESS",
                    "message": f"{app} was maximized."
                }

            return {
                "status": "UNVERIFIED",
                "message": f"{app} maximize not confirmed."
            }

    except Exception as error:
        return {
            "status": "FAILED",
            "message": str(error)
        }


# ==========================================
# STANDALONE TESTS
# ==========================================

class FakeWindows:
    """Simulated Windows controls."""

    def __init__(self):
        self.minimized = False
        self.maximized = False
        self.foreground = None

    def IsIconic(self, hwnd):
        return self.minimized

    def IsZoomed(self, hwnd):
        return self.maximized

    def ShowWindow(self, hwnd, command):

        if command == SW_MINIMIZE:
            self.minimized = True
            self.maximized = False

        elif command == SW_MAXIMIZE:
            self.maximized = True
            self.minimized = False

        elif command == SW_RESTORE:
            self.minimized = False
            self.maximized = False

        return 1

    def SetForegroundWindow(self, hwnd):
        self.foreground = hwnd
        return 1

    def GetForegroundWindow(self):
        return self.foreground


def run_tests():

    print("\nJARVIS V7.14.3 - WINDOW CONTROL TEST\n")

    fake = FakeWindows()
    finder = lambda app: [12345]

    result = control_window(
        "discord",
        "activate",
        window_finder=finder,
        window_api=fake
    )

    assert result["status"] == "SUCCESS"
    print("TEST 1: PASS - Activate Discord")

    result = control_window(
        "edge",
        "minimize",
        window_finder=finder,
        window_api=fake
    )

    assert result["status"] == "SUCCESS"
    print("TEST 2: PASS - Minimize Edge")

    result = control_window(
        "vscode",
        "maximize",
        window_finder=finder,
        window_api=fake
    )

    assert result["status"] == "SUCCESS"
    print("TEST 3: PASS - Maximize VS Code")

    result = control_window(
        "unknown_app",
        "activate",
        window_finder=finder,
        window_api=fake
    )

    assert result["status"] == "UNSUPPORTED"
    print("TEST 4: PASS - Unknown app blocked")

    result = control_window(
        "edge",
        "delete",
        window_finder=finder,
        window_api=fake
    )

    assert result["status"] == "UNSUPPORTED"
    print("TEST 5: PASS - Unsafe operation blocked")

    result = control_window(
        "discord",
        "activate",
        window_finder=lambda app: [],
        window_api=fake
    )

    assert result["status"] == "NOT_FOUND"
    print("TEST 6: PASS - Missing window handled")

    print("\nWINDOW MANAGEMENT RESULT: 6/6 tests passed")


if __name__ == "__main__":
    run_tests()
