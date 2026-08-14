"""
Port Detector for run_project capability.
Detects expected framework ports, parses port numbers from command stdout/stderr logs,
and tests socket availability.
"""

import logging
import re
import socket
from typing import Optional

logger = logging.getLogger("AURA.Capabilities.RunProject.PortDetector")


class PortDetector:
    """
    Detects listening ports from logs and tests TCP socket availability.
    """

    def detect_port_from_output(self, output_text: str) -> Optional[int]:
        """
        Parse port number from stdout/stderr output using regex patterns.
        Matches patterns like:
        - http://localhost:3000
        - Listening on port 5173
        - Running on http://127.0.0.1:8000
        """
        patterns = [
            r"localhost:(\d{4,5})",
            r"127\.0\.0\.1:(\d{4,5})",
            r"0\.0\.0\.0:(\d{4,5})",
            r"port\s+(\d{4,5})",
            r":(\d{4,5})",
        ]

        for pat in patterns:
            match = re.search(pat, output_text, re.IGNORECASE)
            if match:
                try:
                    port = int(match.group(1))
                    if 1024 <= port <= 65535:
                        logger.info(f"Detected listening port {port} from process output.")
                        return port
                except ValueError:
                    pass
        return None

    def is_port_listening(self, port: int, host: str = "127.0.0.1") -> bool:
        """Test if TCP socket port is open and listening."""
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(0.5)
        try:
            res = sock.connect_ex((host, port))
            sock.close()
            return res == 0
        except Exception:
            return False

    def find_available_port(self, start_port: int, max_attempts: int = 10) -> int:
        """Find an available port starting from start_port."""
        current = start_port
        for _ in range(max_attempts):
            if not self.is_port_listening(current):
                return current
            current += 1
        return start_port
