import asyncio
from winsdk.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus,
)


async def play_spotify_async():
    manager = await GlobalSystemMediaTransportControlsSessionManager.request_async()

    # Alleen Spotify selecteren, niet YouTube of andere apps.
    sessions = manager.get_sessions() or []

    spotify = next(
        (
            session for session in sessions
            if "spotify" in session.source_app_user_model_id.lower()
        ),
        None
    )

    if spotify is None:
        print("Spotify has no active Windows media session.")
        return False

    info = spotify.get_playback_info()

    if info is None:
        print("Spotify playback status is unavailable.")
        return False

    if (
        info.playback_status
        == GlobalSystemMediaTransportControlsSessionPlaybackStatus.PLAYING
    ):
        print("Spotify is already playing.")
        return True

    # Gericht Play uitvoeren, geen toggle.
    success = await spotify.try_play_async()

    if success:
        print("Spotify playback started.")
    else:
        print("Spotify could not start playback.")

    return bool(success)


def play_music():
    return asyncio.run(play_spotify_async())


if __name__ == "__main__":
    play_music()

async def pause_spotify_async():
    manager = await GlobalSystemMediaTransportControlsSessionManager.request_async()

    sessions = manager.get_sessions() or []

    spotify = next(
        (
            session for session in sessions
            if "spotify" in session.source_app_user_model_id.lower()
        ),
        None
    )

    if spotify is None:
        print("Spotify has no active Windows media session.")
        return False

    info = spotify.get_playback_info()

    if info is None:
        return False

    if (
        info.playback_status
        == GlobalSystemMediaTransportControlsSessionPlaybackStatus.PAUSED
    ):
        print("Spotify is already paused.")
        return True

    success = await spotify.try_pause_async()

    if success:
        print("Spotify playback paused.")
    else:
        print("Spotify could not pause playback.")

    return bool(success)


def pause_music():
    return asyncio.run(pause_spotify_async())