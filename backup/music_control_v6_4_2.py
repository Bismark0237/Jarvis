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