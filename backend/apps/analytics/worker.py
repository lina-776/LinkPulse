import json
import os

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from qstash import Receiver

from apps.analytics.geolocation import get_country
from apps.analytics.models import Click


@csrf_exempt
@require_POST
def click_country(request):
    """Called by QStash to fill in the country of one click."""
    current_key = os.getenv("QSTASH_CURRENT_SIGNING_KEY")
    next_key = os.getenv("QSTASH_NEXT_SIGNING_KEY")
    if not current_key or not next_key or not os.getenv("QSTASH_WORKER_URL"):
        return HttpResponse(status=503)

    # 1. Check that the message really comes from QStash.
    try:
        Receiver(current_key, next_key).verify(
            signature=request.headers.get("Upstash-Signature", ""),
            body=request.body.decode(),
            url=os.getenv("QSTASH_WORKER_URL"),
        )
    except Exception:
        return HttpResponse(status=401)

    # 2. Read the message.
    try:
        data = json.loads(request.body)
        click_id = int(data["click_id"])
        ip = str(data["ip"])
    except (ValueError, KeyError, TypeError):
        return HttpResponse(status=400)

    # 3. Fill in the country, only if it's still empty.
    Click.objects.filter(pk=click_id, country="").update(country=get_country(ip))
    return HttpResponse(status=200)
