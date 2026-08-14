"""
production_monitor HTTP Probe Engine.
Executes safe, low-overhead HTTP GET/HEAD requests with latency measurement, secret token redaction, and response size limits.
"""

import re
import socket
import time
import urllib.error
import urllib.request
from typing import Dict, List, Optional

from capabilities.developer.production_monitor.configuration import ProductionMonitorConfig
from capabilities.developer.production_monitor.provider import MonitoringProvider, ProbeResult


class HTTPMonitor(MonitoringProvider):
    """Executes HTTP probes against target URLs."""

    def __init__(self, config: Optional[ProductionMonitorConfig] = None):
        self.config = config or ProductionMonitorConfig()

    def redact_secrets(self, text: str, custom_patterns: Optional[List[str]] = None) -> str:
        """Sanitizes sensitive tokens, keys, and authorization headers from text strings."""
        if not text:
            return text

        patterns = list(self.config.sensitive_keywords)
        if custom_patterns:
            patterns.extend(custom_patterns)

        sanitized = text
        for kw in patterns:
            # Mask kv pairs like api_key=xyz, "token": "xyz", Bearer xyz
            sanitized = re.sub(
                rf"(?i)({kw}\s*[:=]\s*)[^\s,\"';]+",
                r"\1[REDACTED]",
                sanitized,
            )
            sanitized = re.sub(
                rf"(?i)(Bearer\s+)[A-Za-z0-9\-\._~\+\/]+=*",
                r"\1[REDACTED]",
                sanitized,
            )

        return sanitized

    def probe(
        self,
        url: str,
        timeout: float = 5.0,
        headers: Optional[Dict[str, str]] = None,
    ) -> ProbeResult:
        """
        Executes HTTP probe against specified target URL.
        """
        req_headers = {"User-Agent": "AURA-Production-Monitor/1.0"}
        if headers:
            req_headers.update(headers)

        req = urllib.request.Request(url, headers=req_headers, method="GET")

        start_time = time.perf_counter()
        probe_timestamp = time.time()

        status_code: Optional[int] = None
        resp_headers: Dict[str, str] = {}
        body = ""
        error_msg: Optional[str] = None

        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                status_code = resp.status
                resp_headers = dict(resp.headers)

                # Read response body with size limit guard
                raw_body = resp.read(self.config.max_response_bytes)
                body = raw_body.decode("utf-8", errors="replace")

        except urllib.error.HTTPError as e:
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            status_code = e.code
            resp_headers = dict(e.headers)
            try:
                raw_body = e.read(self.config.max_response_bytes)
                body = raw_body.decode("utf-8", errors="replace")
            except Exception:
                body = ""
            error_msg = f"HTTP Error {e.code}: {e.reason}"

        except urllib.error.URLError as e:
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            if isinstance(e.reason, socket.timeout):
                error_msg = f"Timeout error: Request timed out after {timeout}s"
            else:
                error_msg = f"URL Error: {e.reason}"

        except socket.timeout:
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            error_msg = f"Socket timeout: Request timed out after {timeout}s"

        except Exception as e:
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            error_msg = f"Probe connection error: {str(e)}"

        # Redact secret tokens from body & headers
        body = self.redact_secrets(body)
        sanitized_headers = {k: self.redact_secrets(v) for k, v in resp_headers.items()}

        return ProbeResult(
            url=url,
            status_code=status_code,
            latency_ms=elapsed_ms,
            headers=sanitized_headers,
            body=body,
            error=error_msg,
            timestamp=probe_timestamp,
        )
