import logging
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from fitvision_ml import storage
from fitvision_ml.analysis import analyze_video
from fitvision_ml.callback import backend_client, get_video_url, send_result
from fitvision_ml.download import download_video
from fitvision_ml.schemas import AnalysisRequest

logger = logging.getLogger(__name__)


@contextmanager
def single_worker():
    # Keep an exclusive lock on a separate file so API writes remain possible
    lock_path = storage.DB_PATH.with_suffix(".worker.lock")
    with closing(sqlite3.connect(lock_path, timeout=0)) as lock:
        try:
            lock.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as error:
            raise RuntimeError("Cannot lock the queue. Is another worker running?") from error
        yield


def download_task_video(client: httpx.Client, task: AnalysisRequest, path: Path) -> None:
    try:
        download_video(str(task.videoUrl), path)
    except httpx.HTTPStatusError as error:
        if error.response.status_code not in (401, 403):
            raise
        fresh_url = get_video_url(client, task.analysisId)
        download_video(fresh_url, path)


def process_task(client: httpx.Client, task: AnalysisRequest) -> None:
    analysis_id = task.analysisId
    logger.info("Processing %s", analysis_id)
    with TemporaryDirectory() as directory:
        path = Path(directory) / "video.mp4"
        try:
            download_task_video(client, task, path)
        except (
            httpx.HTTPError,
            httpx.InvalidURL,
            OSError,
            ValueError,
            KeyError,
            TypeError,
        ) as error:
            logger.warning("Download failed for %s (%s)", analysis_id, type(error).__name__)
            if not storage.retry_download(analysis_id):
                storage.save_error(analysis_id, "VIDEO_DOWNLOAD_FAILED", "Could not download video")
            return

        try:
            result = analyze_video(path, task.trackedSide.lower())
            storage.save_result(analysis_id, result)
        except sqlite3.Error:
            raise
        except Exception as error:
            logger.error("Analysis failed for %s (%s)", analysis_id, type(error).__name__)
            storage.save_error(analysis_id, "ANALYSIS_FAILED", "Could not analyze video")


def deliver_pending(client: httpx.Client) -> bool:
    pending = storage.pending_callback()
    if pending is None:
        return False

    analysis_id, result, attempts = pending
    try:
        send_result(client, analysis_id, result)
    except httpx.HTTPError as error:
        reason = (
            error.response.status_code
            if isinstance(error, httpx.HTTPStatusError)
            else type(error).__name__
        )
        logger.warning("Callback failed for %s (%s), will retry", analysis_id, reason)
        # Retry after 5, 10, 20, ... seconds, up to 5 minutes
        delay = min(300, 5 * 2 ** min(attempts, 6))
        storage.record_delivery(analysis_id, retry_after=delay)
    else:
        storage.record_delivery(analysis_id)
        logger.info("Delivered %s for %s", result["status"], analysis_id)
    return True


def run_worker(client: httpx.Client) -> None:
    storage.init_db()
    with single_worker():
        logger.info("Worker started for %s", storage.DB_PATH)
        recover = True
        while True:
            try:
                if recover:
                    storage.recover_tasks()
                    recover = False

                delivered_or_attempted = deliver_pending(client)
                task = storage.claim_task()
                if task is not None:
                    process_task(client, task)
                elif not delivered_or_attempted:
                    time.sleep(1)
            except (sqlite3.OperationalError, OSError) as error:
                logger.warning("Storage unavailable (%s), will retry", type(error).__name__)
                recover = True
                time.sleep(5)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    with backend_client() as client:
        try:
            run_worker(client)
        except KeyboardInterrupt:
            logger.info("Worker stopped")
