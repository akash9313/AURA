import asyncio
import logging
import urllib.request
from typing import Any, Dict, Optional, Tuple

from capabilities.developer.run_project.port_detector import PortDetector
from capabilities.developer.run_project.process_manager import ManagedProcess, ProcessState
from verification.models import GoalVerificationResult
from verification.service import GoalVerificationService

logger = logging.getLogger("AURA.Capabilities.RunProject.Verifier")


class RunProjectVerifier:
    def __init__(
        self,
        port_detector: Optional[PortDetector] = None,
        goal_verifier: Optional[GoalVerificationService] = None,
    ):
        self.port_detector = port_detector or PortDetector()
        self.goal_verifier = goal_verifier or GoalVerificationService()

    async def verify_project_ready(
        self,
        project_name: str,
        managed_process: ManagedProcess,
        port: Optional[int] = None,
        max_wait_sec: float = 15.0,
    ) -> Tuple[bool, Dict[str, Any]]:
        evidence: Dict[str, Any] = {
            "project_name": project_name,
            "pid": managed_process.pid,
            "process_alive": False,
            "port": port,
            "port_listening": False,
            "http_200_ok": False,
            "verification_status": "failed",
        }

        state = await managed_process.poll_state()
        if state in (ProcessState.FAILED, ProcessState.CRASHED):
            return False, evidence

        evidence["process_alive"] = True

        detected_port = port or self.port_detector.detect_port_from_output(
            "\n".join(managed_process.monitor.stdout_lines + managed_process.monitor.stderr_lines)
        )

        if detected_port:
            evidence["port"] = detected_port
            start_time = asyncio.get_running_loop().time()

            while (asyncio.get_running_loop().time() - start_time) < max_wait_sec:
                if await managed_process.poll_state() in (ProcessState.FAILED, ProcessState.CRASHED):
                    break

                port_open = self.port_detector.is_port_listening(detected_port)
                if port_open:
                    evidence["port_listening"] = True
                    http_ok = await self._check_http_200(detected_port)
                    evidence["http_200_ok"] = http_ok
                    if http_ok:
                        break

                await asyncio.sleep(0.5)

        v_res: GoalVerificationResult = await self.goal_verifier.verify_goal(
            goal_id=f"run_proj_{project_name}",
            goal_description=f"Run project {project_name}",
            expected_outcome={
                "process_running": True,
                "port_listening": evidence["port_listening"],
            },
        )

        is_verified = evidence["process_alive"] and (evidence["port_listening"] or not port or v_res.verified)
        evidence["verification_status"] = "verified" if is_verified else "failed"
        evidence["summary"] = v_res.reason

        return is_verified, evidence

    async def _check_http_200(self, port: int) -> bool:
        url = f"http://localhost:{port}"
        try:
            req = urllib.request.urlopen(url, timeout=1.0)
            return req.status in (200, 301, 302, 304)
        except Exception:
            return False
