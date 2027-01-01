import json
import logging
import os
from http.client import HTTPException
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)


def send_click_to_queue(click_id, ip):
    """Ask QStash to call our worker. Never breaks the redirect."""
    token = os.getenv("QSTASH_TOKEN")
    queue_url = os.getenv("QSTASH_URL")
    worker_url = os.getenv("QSTASH_WORKER_URL")
    if not (token and queue_url and worker_url and ip):
        return

    try:
        request = Request(
            f"{queue_url.rstrip('/')}/v2/publish/{worker_url}",
            data=json.dumps({"click_id": click_id, "ip": ip}).encode(),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urlopen(request, timeout=1):
            pass
    except (OSError, ValueError, HTTPException):
        logger.warning("Could not queue click %s", click_id)
