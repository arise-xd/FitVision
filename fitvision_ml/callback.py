from uuid import UUID

import httpx
from pydantic import AnyHttpUrl

from fitvision_ml.config import get_backend_url, get_token


def backend_client() -> httpx.Client:
    url = get_backend_url()
    headers = {"Authorization": f"Bearer {get_token().get_secret_value()}"}
    if httpx.URL(url).host.endswith((".ngrok-free.dev", ".ngrok-free.app", ".ngrok.app")):
        headers["ngrok-skip-browser-warning"] = "true"

    return httpx.Client(base_url=url, headers=headers, timeout=10.0, follow_redirects=False)


def get_video_url(client: httpx.Client, analysis_id: UUID) -> str:
    response = client.get(f"/internal/analyses/{analysis_id}/video-url")
    response.raise_for_status()
    return str(AnyHttpUrl(response.json()["videoUrl"]))


def send_result(client: httpx.Client, analysis_id: UUID, result: dict) -> None:
    response = client.put(f"/internal/analyses/{analysis_id}/result", json=result)
    response.raise_for_status()
    if response.status_code != 204:
        raise httpx.HTTPError("Backend did not confirm delivery with 204")
