"""
SSRF protection helper for user-submitted URLs (SRS Section 7.12).
Permits only HTTP/HTTPS and blocks localhost, private IPs, and cloud metadata endpoints.
"""
import ipaddress
import socket
from urllib.parse import urlparse


def validate_safe_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only http and https URLs are permitted")
    hostname = parsed.hostname
    if not hostname:
        raise ValueError("Invalid URL hostname")
    if hostname.lower() in ("localhost", "127.0.0.1", "0.0.0.0", "::1", "169.254.169.254"):
        raise ValueError("Access to local or metadata addresses is blocked")
    try:
        ip_str = socket.gethostbyname(hostname)
        ip = ipaddress.ip_address(ip_str)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise ValueError("Target resolves to a restricted IP range")
    except socket.gaierror:
        # In offline/test environments DNS may fail; still block obvious private IPs
        try:
            ip = ipaddress.ip_address(hostname)
            if ip.is_private or ip.is_loopback or ip.is_link_local:
                raise ValueError("Target is a restricted IP")
        except ValueError as e:
            if "restricted" in str(e):
                raise
    return url.strip()
