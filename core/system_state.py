
import asyncio
import psutil
from pycaw.pycaw import AudioUtilities
from winsdk.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus,
)


def get_windows_volume():
    """Lees het werkelijke Windows-volume uit."""
    try:
        speakers = AudioUtilities.GetSpeakers()
        volume = speakers.EndpointVolume
        level = volume.GetMasterVolumeLevelScalar()

        return round(level * 100)

    except Exception as error:
        print(f"Volume read error: {error}")
        return None


async def get_spotify_status_async():
    """Lees de Spotify-afspeelstatus uit Windows."""
    try:
        manager = (
            await GlobalSystemMediaTransportControlsSessionManager.request_async()
        )

        sessions = manager.get_sessions() or []

        spotify = next(
            (
                session for session in sessions
                if "spotify" in session.source_app_user_model_id.lower()
            ),
            None
        )

        if spotify is None:
            return "unknown"

        info = spotify.get_playback_info()

        if info is None:
            return "unknown"

        status = info.playback_status

        if status == GlobalSystemMediaTransportControlsSessionPlaybackStatus.PLAYING:
            return "playing"

        if status == GlobalSystemMediaTransportControlsSessionPlaybackStatus.PAUSED:
            return "paused"

        return "stopped_or_other"

    except Exception as error:
        print(f"Spotify status error: {error}")
        return "unknown"


# ==========================================
# JARVIS V7.6.2 - SPOTIFY TRACK DETECTION
# ==========================================

async def get_spotify_track_async():
    """
    Lees de titel en artiest van het huidige
    Spotify-nummer via Windows Media Sessions.
    """

    try:
        manager = await (
            GlobalSystemMediaTransportControlsSessionManager.request_async()
        )

        sessions = manager.get_sessions() or []

        spotify = next(
            (
                session for session in sessions
                if "spotify" in session.source_app_user_model_id.lower()
            ),
            None
        )

        if spotify is None:
            return None

        properties = await spotify.try_get_media_properties_async()

        if properties is None:
            return None

        title = (properties.title or "").strip()
        artist = (properties.artist or "").strip()

        if not title:
            return None

        return {
            "title": title,
            "artist": artist
        }

    except Exception as error:
        print(f"Spotify track detection error: {error}")
        return None

# ==========================================
# JARVIS V7.6.3 - SPOTIFY PROCESS DETECTION
# ==========================================

def is_spotify_running():
    """
    Controleert of het Spotify-proces
    daadwerkelijk op Windows draait.
    """

    try:
        for process in psutil.process_iter(["name"]):

            name = process.info.get("name") or ""

            if name.lower() == "spotify.exe":
                return True

        return False

    except (psutil.Error, OSError) as error:
        print(f"Spotify process check error: {error}")
        return None

def get_system_state():
    """Lees de werkelijke Windows- en Spotify-status."""

    return {
        "spotify": asyncio.run(get_spotify_status_async()),
        "spotify_track": asyncio.run(get_spotify_track_async()),
        "spotify_running": is_spotify_running(),
        "volume": get_windows_volume(),
        "last_action": None
    }

if __name__ == "__main__":

    state = get_system_state()

    print("\nCURRENT COMPUTER STATE")
    print("----------------------")
    print("Spotify:", state["spotify"])
    print("Track:", state["spotify_track"])
    print("Volume:", state["volume"])
    print("Last action:", state["last_action"])
    print("Spotify process:", state["spotify_running"])