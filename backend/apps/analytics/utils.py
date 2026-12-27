
def parse_user_agent(user_agent):
    """Extract basic browser, operating system and device information."""

    ua = user_agent.lower() if isinstance(user_agent, str) else ""

    browser = "Unknown"
    operating_system = "Unknown"
    device_category = "Desktop"

    # Browser detection
    if "edg/" in ua or "edga/" in ua or "edgios/" in ua:
        browser = "Edge"

    elif "opr/" in ua or "opera/" in ua:
        browser = "Opera"

    elif "firefox/" in ua or "fxios/" in ua:
        browser = "Firefox"

    elif "chrome/" in ua or "crios/" in ua:
        browser = "Chrome"

    elif "safari/" in ua:
        browser = "Safari"

    # Operating system and device detection
    if "iphone" in ua or "ipad" in ua or "ipod" in ua:
        operating_system = "iOS"

        if "ipad" in ua:
            device_category = "Tablet"
        else:
            device_category = "Mobile"

    elif "android" in ua:
        operating_system = "Android"

        if "mobile" in ua:
            device_category = "Mobile"
        else:
            device_category = "Tablet"

    elif "windows" in ua:
        operating_system = "Windows"

    elif "mac os" in ua or "macintosh" in ua:
        operating_system = "macOS"

    elif "linux" in ua:
        operating_system = "Linux"

    return {
        "browser": browser,
        "operating_system": operating_system,
        "device_category": device_category,
    }
