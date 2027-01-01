import ipaddress
import json
from http.client import HTTPException
from urllib.request import urlopen


def get_country(ip):
    """Return the country for an IP address, or "Unknown"."""
    try:
        # Private addresses are not geolocated, so we can skip the request for them.
        if not ipaddress.ip_address(ip).is_global:
            return "Unknown"

        # Ask ipwho.is, and give up if it stays silent for 2 seconds.
        with urlopen(f"https://ipwho.is/{ip}", timeout=2) as response:
            data = json.load(response)
    except (OSError, ValueError, HTTPException):
        return "Unknown"

    if not data.get("success"):
        return "Unknown"

    return data.get("country") or "Unknown"
