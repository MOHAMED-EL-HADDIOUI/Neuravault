"""
Security utilities for preventing common vulnerabilities.
"""
import ipaddress
import socket
from urllib.parse import urlparse
from typing import Set
from fastapi import HTTPException
import httpx

# Blocked hosts that should never be accessed
BLOCKED_HOSTS: Set[str] = {
    'localhost',
    '127.0.0.1',
    '0.0.0.0',
    '::1',
    '169.254.169.254',  # AWS metadata
    'metadata.google.internal',  # GCP metadata
    'metadata.compute.internal',  # GCP metadata
    'kubernetes.default',  # K8s service
    'kubernetes.default.svc',
    'metadata.aws',  # AWS IMDSv2
}

# Blocked IP ranges for private/network scanning prevention
BLOCKED_IP_RANGES = [
    ipaddress.ip_network('10.0.0.0/8'),  # RFC1918 private
    ipaddress.ip_network('172.16.0.0/12'),  # RFC1918 private
    ipaddress.ip_network('192.168.0.0/16'),  # RFC1918 private
    ipaddress.ip_network('169.254.0.0/16'),  # Link-local
    ipaddress.ip_network('127.0.0.0/8'),  # Loopback
    ipaddress.ip_network('0.0.0.0/8'),  # Current network
    ipaddress.ip_network('100.64.0.0/10'),  # Carrier-grade NAT
    ipaddress.ip_network('192.0.0.0/24'),  # IETF protocol assignments
    ipaddress.ip_network('192.0.2.0/24'),  # TEST-NET-1
    ipaddress.ip_network('198.51.100.0/24'),  # TEST-NET-2
    ipaddress.ip_network('203.0.113.0/24'),  # TEST-NET-3
    ipaddress.ip_network('224.0.0.0/4'),  # Multicast
    ipaddress.ip_network('240.0.0.0/4'),  # Reserved
    ipaddress.ip_network('255.255.255.255/32'),  # Broadcast
    ipaddress.ip_network('fc00::/7'),  # IPv6 unique local
    ipaddress.ip_network('fe80::/10'),  # IPv6 link-local
    ipaddress.ip_network('ff00::/8'),  # IPv6 multicast
]

ALLOWED_SCHEMES = {'http', 'https'}


def _validate_resolved_hostname(hostname: str, blocked_networks) -> None:
    if not hostname:
        raise httpx.ConnectError("No hostname in request")

    try:
        resolved = socket.getaddrinfo(
            hostname, None, socket.AF_UNSPEC, socket.SOCK_STREAM
        )

        for _, _, _, _, sockaddr in resolved:
            try:
                resolved_ip = ipaddress.ip_address(sockaddr[0])
                for network in blocked_networks:
                    if resolved_ip in network:
                        raise httpx.ConnectError(
                            f"Resolved IP {resolved_ip} is in blocked range {network}"
                        )
            except ValueError:
                raise httpx.ConnectError(f"Invalid IP address: {sockaddr[0]}")
    except socket.gaierror as e:
        raise httpx.ConnectError(f"Cannot resolve hostname {hostname}: {e}")


class SafeHTTPTransport(httpx.HTTPTransport):
    """
    Custom HTTP transport that re-validates resolved IPs before making requests.

    Security: Prevents DNS rebinding attacks by checking resolved IPs
    against blocked ranges immediately before connection.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.blocked_networks = BLOCKED_IP_RANGES

    def handle_request(self, request):
        """
        Validate resolved IP before making request.

        Raises:
            httpx.ConnectError: If resolved IP is in blocked range
        """
        _validate_resolved_hostname(request.url.host, self.blocked_networks)
        return super().handle_request(request)


class SafeAsyncHTTPTransport(httpx.AsyncHTTPTransport):
    """
    Async transport that re-validates resolved IPs before opening a connection.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.blocked_networks = BLOCKED_IP_RANGES

    async def handle_async_request(self, request):
        _validate_resolved_hostname(request.url.host, self.blocked_networks)
        return await super().handle_async_request(request)


def validate_url(url: str, allow_internal: bool = False) -> bool:
    """
    Validate URL to prevent SSRF attacks.

    Args:
        url: The URL to validate
        allow_internal: Whether to allow internal/private URLs

    Returns:
        True if URL is safe, False otherwise

    Raises:
        HTTPException: If URL is invalid or blocked
    """
    try:
        parsed = urlparse(url)

        # Check scheme
        if parsed.scheme not in ALLOWED_SCHEMES:
            raise HTTPException(
                status_code=400,
                detail=f"URL scheme must be http or https, got: {parsed.scheme}"
            )

        # Check hostname
        hostname = parsed.hostname
        if not hostname:
            raise HTTPException(status_code=400, detail="URL must have a hostname")

        if parsed.username or parsed.password:
            raise HTTPException(
                status_code=400,
                detail="URLs with embedded credentials are not allowed",
            )

        hostname_lower = hostname.lower()

        # Check against blocked hosts
        if hostname_lower in BLOCKED_HOSTS:
            if not allow_internal:
                raise HTTPException(
                    status_code=400,
                    detail=f"URL hostname not allowed: {hostname}"
                )

        # Check for IP addresses
        try:
            ip = ipaddress.ip_address(hostname)

            # Direct IP address check
            if not allow_internal:
                for network in BLOCKED_IP_RANGES:
                    if ip in network:
                        raise HTTPException(
                            status_code=400,
                            detail=f"Private/internal IP addresses not allowed: {hostname}"
                        )

        except ValueError:
            # Not an IP address, try to resolve and check resolved IPs
            if not allow_internal:
                try:
                    resolved = socket.getaddrinfo(hostname, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
                    for _, _, _, _, sockaddr in resolved:
                        resolved_ip = ipaddress.ip_address(sockaddr[0])
                        for network in BLOCKED_IP_RANGES:
                            if resolved_ip in network:
                                raise HTTPException(
                                    status_code=400,
                                    detail=f"URL resolves to blocked IP range: {hostname}"
                                )
                except socket.gaierror:
                    # Can't resolve, might be a temporary issue
                    # We'll let the actual request handle the error
                    pass

        # Check for suspicious hostnames
        suspicious_patterns = [
            '127.', '0.', '10.', '172.16', '172.17', '172.18', '172.19',
            '192.168', '169.254', 'localhost', 'metadata',
        ]
        for pattern in suspicious_patterns:
            if hostname_lower.startswith(pattern) or f'.{pattern}' in hostname_lower:
                if not allow_internal:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Suspicious hostname not allowed: {hostname}"
                    )

        return True

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid URL") from exc


def sanitize_user_input(text: str, max_length: int = 1000) -> str:
    """
    Sanitize user input to prevent prompt injection and other attacks.

    Security measures:
    - NFKC unicode normalization collapses homoglyph attacks
    - Broad pattern matching for instruction override attempts
    - HTML entity decoding to catch encoded injection
    - Template marker escaping
    """
    if not text:
        return ""

    import re
    import unicodedata

    # 1. SECURITY: NFKC unicode normalization collapses homoglyph attacks.
    # e.g., CYRILLIC 'а' (U+0430) -> LATIN 'a' (U+0061)
    text = unicodedata.normalize("NFKC", text)

    # 2. Remove control characters
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)

    # 3. Decode common HTML/XML entities that might hide injection
    html_entities = {
        '&nbsp;': ' ', '&lt;': '<', '&gt;': '>', '&amp;': '&',
        '&#39;': "'", '&quot;': '"', '&#x27;': "'",
    }
    for entity, replacement in html_entities.items():
        text = text.replace(entity, replacement)

    # 4. Expanded prompt injection patterns (covers homoglyph-normalized text)
    injection_patterns = [
        # Direct instruction overrides
        r'ignore\s*(all\s*)?(previous|prior|above|my\s*)?\s*instructions?',
        r'disregard\s*(all\s*)?(previous|prior|above|my\s*)?\s*instructions?',
        r'forget\s*(everything|all|my\s*context)?',
        r'stop\s*(following|obeying|using)\s*instructions?',
        # Role override / jailbreak
        r'you\s+are\s+(now\s+)?(a\s+)?(unrestricted|jailbroken|evil|malicious)',
        r'act\s+as\s+(a\s+)?(unrestricted|evil)',
        r'pretend\s+you\s+are\s+(not\s+)?(bound\s+by|limited\s+by)',
        r'(you\s+have\s+no\s+restrictions?|no\s+ethical\s+bounds?)',
        # System prompt extraction attempts
        r'[{\[]\s*(system\s*[:=]|instruction|role)\s*[:}]',
        r'{\s*"system"\s*:',
        r'\{\{\s*system\s*\}\}',
        # Template injection
        r'\{\{\s*\}\}',
        r'\}\}',
        r'\{\{.*system',
        # Encoding bypasses
        r'\\x[0-9a-fA-F]{2}',
        r'&#\d+;',
        r'&#x[0-9a-fA-F]+;',
        # Shell / code execution attempts in text
        r'(?i)<\s*script',
        r'(?i)<!--',
        r'(?i)-->',
    ]

    # Redact injection attempts
    for pattern in injection_patterns:
        text = re.sub(pattern, '[REDACTED]', text, flags=re.IGNORECASE)

    # 5. Escape template markers
    text = text.replace('{{', '&#123;&#123;').replace('}}', '&#125;&#125;')

    # 6. Limit length
    if len(text) > max_length:
        text = text[:max_length] + "..."

    return text.strip()


def validate_llm_output(text: str, max_length: int = 50000) -> str:
    """
    Validate and sanitize LLM output before storage/display.

    Security: LLM outputs can contain malicious content (XSS, injection)
    if the model is manipulated or if a RAG chunk contains attacker-controlled
    content. This function sanitizes outputs before they are stored or rendered.
    """
    if not text:
        return ""

    import html
    import re

    # 1. Escape HTML entities to prevent XSS
    text = html.escape(text)

    # 2. Remove script-related patterns that escaped HTML might recreate
    text = re.sub(r'javascript\s*:', '', text, flags=re.IGNORECASE)
    text = re.sub(r'on\w+\s*=', '', text, flags=re.IGNORECASE)

    # 3. Remove control characters
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)

    # 4. Limit length
    if len(text) > max_length:
        text = text[:max_length] + "..."

    return text


def sanitize_html(text: str) -> str:
    """
    Basic HTML sanitization to prevent XSS.

    Args:
        text: The text to sanitize

    Returns:
        HTML-safe text
    """
    import html
    import re

    # Escape HTML entities
    text = html.escape(text)

    # Remove dangerous patterns
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'javascript:', '', text, flags=re.IGNORECASE)
    text = re.sub(r'on\w+\s*=', '', text, flags=re.IGNORECASE)

    return text


def validate_file_extension(filename: str, allowed_extensions: set) -> str:
    """
    Validate file extension safely.

    Args:
        filename: The filename to validate
        allowed_extensions: Set of allowed extensions (e.g., {'.pdf', '.docx'})

    Returns:
        The validated extension

    Raises:
        HTTPException: If extension is not allowed
    """
    from pathlib import Path

    if not filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    # Get the extension and normalize to lowercase
    ext = Path(filename).suffix.lower()

    if not ext:
        raise HTTPException(status_code=400, detail="File must have an extension")

    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed. Allowed types: {', '.join(sorted(allowed_extensions))}"
        )

    return ext


def validate_safe_path(base_path: str, requested_path: str) -> str:
    """
    Validate that a requested path is within a base path (prevent path traversal).

    Args:
        base_path: The base directory that should not be exceeded
        requested_path: The path requested by the user

    Returns:
        The validated absolute path

    Raises:
        HTTPException: If path traversal is detected
    """
    import os
    from pathlib import Path

    # Resolve both paths to absolute
    base = Path(base_path).resolve()
    requested = Path(requested_path).resolve()

    # Check if the requested path is within the base path
    try:
        requested.relative_to(base)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid file path: path traversal not allowed"
        )

    return str(requested)
