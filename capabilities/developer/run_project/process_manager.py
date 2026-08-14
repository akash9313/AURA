import asyncio
import logging
import time
from typing import Dict, Optional

from capabilities.developer.run_project.models import ProcessState
from capabilities.developer.run_project.output_monitor import OutputMonitor

logger = logging.getLogger("AURA.Capabilities.RunProject.ProcessManager")


class ManagedProcess:
    def __init__(self, command: str, cwd: str, process: asyncio.subprocess.Process):
        self.command = command
        self.cwd = cwd
        self.process = process
        self.pid = process.pid
        self.state = ProcessState.STARTING
        self.start_time = time.time()
        self.monitor = OutputMonitor()
        self.exit_code: Optional[int] = None

    async def poll_state(self) -> ProcessState:
        if self.process.returncode is not None:
            self.exit_code = self.process.returncode
            if self.exit_code == 0 and self.state == ProcessState.READY:
                self.state = ProcessState.STOPPED
            else:
                self.state = ProcessState.CRASHED if self.exit_code != 0 else ProcessState.STOPPED
            return self.state

        is_ready, is_failed, _, _ = self.monitor.analyze_status()
        if is_failed:
            self.state = ProcessState.FAILED
        elif is_ready:
            self.state = ProcessState.READY
        else:
            self.state = ProcessState.RUNNING

        return self.state

    async def terminate(self) -> None:
        self.state = ProcessState.STOPPING
        try:
            self.process.terminate()
            await asyncio.sleep(0.1)
            if self.process.returncode is None:
                self.process.kill()
            self.state = ProcessState.STOPPED
        except Exception:
            pass


class ProcessManager:
    def __init__(self):
        self._active_processes: Dict[int, ManagedProcess] = {}

    async def start_process(self, command: str, cwd: str) -> ManagedProcess:
        proc = await asyncio.create_subprocess_shell(
            command,
            cwd=cwd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        managed = ManagedProcess(command=command, cwd=cwd, process=proc)
        self._active_processes[proc.pid] = managed

        asyncio.create_task(self._read_stream(proc.stdout, managed.monitor.append_stdout))
        asyncio.create_task(self._read_stream(proc.stderr, managed.monitor.append_stderr))

        return managed

    async def _read_stream(self, stream, callback) -> None:
        if not stream:
            return
        while True:
            line = await stream.readline()
            if not line:
                break
            try:
                callback(line.decode("utf-8", errors="ignore"))
            except Exception:
                pass
