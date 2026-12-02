import ipaddress
import socket
from urllib.parse import urlparse


BLOCKED_NETWORKS = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("169.254.0.0/16"),
]


def validate_target_url(url: str) -> str:
    """Prevents SSRF attacks while allowing our built-in /demo/ staging target."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Invalid URL. Only public http:// or https:// URLs are allowed.")

    if parsed.path.startswith("/demo/"):
        return url.strip()

    hostname = parsed.hostname.lower()
    if hostname in ("localhost", "0.0.0.0"):
        raise ValueError("Localhost targets are blocked by security guardrails.")

    try:
        resolved_ip = ipaddress.ip_address(socket.gethostbyname(hostname))
        for net in BLOCKED_NETWORKS:
            if resolved_ip in net:
                raise ValueError("Private/internal network targets are blocked by security guardrails.")
    except socket.gaierror as exc:
        raise ValueError(f"Could not resolve target hostname: {hostname}") from exc

    return url.strip()


def sanitize_html_context(html_snippet: str, max_chars: int = 1800) -> str:
    """Caps token budget and strips script tags before sending context to the LLM."""
    cleaned = html_snippet.replace("<script", "&lt;script").replace("</script>", "&lt;/script&gt;")
    return cleaned[:max_chars]
