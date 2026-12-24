
# ==========================================
# JARVIS V7.8.2 - WINDOWS NOTIFICATIONS
# ==========================================

from windows_toasts import WindowsToaster, Toast


def show_windows_notification(title, message):
    """
    Display a Windows toast notification.

    Returns True if the notification was
    submitted successfully.
    """

    if not isinstance(title, str) or not title.strip():
        raise ValueError("Notification title is required")

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Notification message is required")

    try:
        toaster = WindowsToaster("JARVIS")

        toast = Toast()
        toast.text_fields = [
            title.strip()[:150],
            message.strip()[:500]
        ]

        toaster.show_toast(toast)

        print("[WINDOWS NOTIFICATION] Submitted")
        return True

    except Exception as error:
        print(f"[WINDOWS NOTIFICATION ERROR] {error}")
        return False


# ==========================================
# STANDALONE TEST
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.8.2 - WINDOWS TEST\n")

    result = show_windows_notification(
        title="JARVIS - System Online",
        message=(
            "Good afternoon, sir. "
            "Your notification system is operational."
        )
    )

    if result:
        print("Notification submitted to Windows.")
        print("Check whether the popup is visible.")
    else:
        print("Notification could not be submitted.")
