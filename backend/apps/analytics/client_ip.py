import os


def get_client_ip(request):
    """Trust X-Forwarded-For only for proxies we know we have."""
    proxies = int(os.getenv("TRUSTED_PROXY_COUNT", "0"))
    header = request.META.get("HTTP_X_FORWARDED_FOR", "")
    addresses = [part.strip() for part in header.split(",") if part.strip()]
    if proxies > 0 and len(addresses) >= proxies:
        return addresses[-proxies]
    return request.META.get("REMOTE_ADDR", "")
