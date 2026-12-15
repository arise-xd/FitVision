from pathlib import Path

import httpx


def download_video(video_url: str, destination: str | Path) -> None:
    with httpx.stream("GET", video_url, timeout=30.0) as response:
        response.raise_for_status()

        with open(destination, "wb") as file:
            for chunk in response.iter_bytes(chunk_size=1024 * 1024):
                file.write(chunk)
