"""
generate_project_readme Service Implementation.
Orchestrates targeted project analysis, evidence-based tech detection, README section building,
preview/write file modes, secret scanning, verification, and Mission Memory recording.
"""

import asyncio
import logging
import os
import time
from typing import Any, Dict, Optional

from capabilities.developer.open_existing_project.locator import ProjectLocator
from capabilities.developer.open_existing_project.models import OpenProjectInputParams
from capabilities.developer.generate_project_readme.configuration import GenerateReadmeConfig
from capabilities.developer.generate_project_readme.events import GenerateReadmeEvent
from capabilities.developer.generate_project_readme.file_writer import FileWriter, PathTraversalError, SecretInDocumentationError
from capabilities.developer.generate_project_readme.models import GenerateReadmeInputParams, GenerateReadmeResult
from capabilities.developer.generate_project_readme.readme_generator import ReadmeGenerator
from capabilities.developer.generate_project_readme.technology_detector import TechnologyDetector
from capabilities.developer.generate_project_readme.verifier import ReadmeVerifier

logger = logging.getLogger("AURA.Capabilities.GenerateReadme.Service")


class GenerateReadmeService:
    """
    Service executing generate_project_readme capability workflow.
    """

    def __init__(
        self,
        bus: Any = None,
        config: Optional[GenerateReadmeConfig] = None,
        memory_service: Any = None,
    ):
        self.bus = bus
        self.config = config or GenerateReadmeConfig()
        self.memory_service = memory_service
        self.locator = ProjectLocator(memory_service=memory_service)
        self.tech_detector = TechnologyDetector()
        self.generator = ReadmeGenerator()
        self.writer = FileWriter(config=self.config)
        self.verifier = ReadmeVerifier()

    async def execute_generate_readme(self, inputs: Dict[str, Any]) -> GenerateReadmeResult:
        """
        Execute generate_project_readme workflow.

        Args:
            inputs: Parameter dictionary.

        Returns:
            GenerateReadmeResult object.
        """
        start_time = time.time()
        params = GenerateReadmeInputParams.from_dict(inputs)
        logger.info(f"Starting generate_project_readme for inputs: {inputs}...")
        self._publish_event(GenerateReadmeEvent.CAPABILITY_STARTED, {"inputs": inputs})

        # 1. Resolve & Validate Project Directory
        if params.project_path and os.path.exists(params.project_path):
            root_path = os.path.abspath(params.project_path)
            meta, candidates = None, []
        else:
            open_params = OpenProjectInputParams(project_name=params.project_name or params.project_path, absolute_path=params.project_path)
            meta, candidates = self.locator.locate_project(open_params)
            root_path = meta.root_path if meta else os.getcwd()
            root_path = os.path.abspath(root_path)

        if not os.path.isdir(root_path):
            err_msg = f"Project directory '{root_path}' does not exist!"
            logger.error(err_msg)
            self._publish_event(GenerateReadmeEvent.CAPABILITY_FAILED, {"error": err_msg})
            return GenerateReadmeResult(
                project_path=root_path,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        self._publish_event(GenerateReadmeEvent.PROJECT_ANALYSIS_STARTED, {"path": root_path})

        # 2. Targeted Technology Inspection
        technologies, files_analyzed, metadata = self.tech_detector.detect_technologies(root_path)
        self._publish_event(GenerateReadmeEvent.PROJECT_ANALYZED, {"files": files_analyzed})
        self._publish_event(GenerateReadmeEvent.TECHNOLOGY_DETECTED, {"technologies": technologies})

        proj_name = params.project_name or metadata.get("name") or os.path.basename(root_path)

        # 3. Read Existing README if present
        target_readme_file = os.path.join(root_path, params.output_path)
        existing_content: Optional[str] = None
        if os.path.exists(target_readme_file):
            self._publish_event(GenerateReadmeEvent.README_ANALYSIS_STARTED, {"file": target_readme_file})
            try:
                with open(target_readme_file, "r", encoding="utf-8") as f:
                    existing_content = f.read()
            except Exception as e:
                logger.warning(f"Failed to read existing README file: {e}")

        # 4. Generate README Markdown Content
        self._publish_event(GenerateReadmeEvent.README_GENERATION_STARTED, {"mode": params.mode})
        md_content, sections_gen, sections_upd = self.generator.generate_readme_markdown(
            root_path=root_path,
            proj_name=proj_name,
            technologies=technologies,
            metadata=metadata,
            existing_readme_content=existing_content,
            mode=params.mode,
        )

        if params.mode == "preview":
            self._publish_event(GenerateReadmeEvent.README_PREVIEW_READY, {"preview_length": len(md_content)})

        # 5. Write File / Preview Mode Guard
        try:
            ok_write, final_path, write_msg = self.writer.write_readme(
                root_path=root_path,
                content=md_content,
                output_filename=params.output_path,
                mode=params.mode,
                overwrite=params.overwrite,
            )
        except (PathTraversalError, SecretInDocumentationError, Exception) as e:
            err_msg = f"README write failed: {e}"
            logger.error(err_msg)
            self._publish_event(GenerateReadmeEvent.CAPABILITY_FAILED, {"error": err_msg})
            return GenerateReadmeResult(
                project_name=proj_name,
                project_path=root_path,
                readme_path=target_readme_file,
                mode=params.mode,
                status="failed",
                error=err_msg,
                execution_duration=time.time() - start_time,
            )

        if not ok_write:
            self._publish_event(GenerateReadmeEvent.CAPABILITY_FAILED, {"error": write_msg})
            return GenerateReadmeResult(
                project_name=proj_name,
                project_path=root_path,
                readme_path=final_path,
                mode=params.mode,
                status="failed",
                error=write_msg,
                execution_duration=time.time() - start_time,
            )

        if params.mode != "preview":
            self._publish_event(GenerateReadmeEvent.README_WRITTEN, {"path": final_path})

        # 6. Empirical Verification
        self._publish_event(GenerateReadmeEvent.README_VERIFICATION_STARTED, {"path": final_path})
        is_verified, evidence = await self.verifier.verify_readme(
            root_path=root_path,
            readme_path=final_path,
            content=md_content,
            mode=params.mode,
        )
        self._publish_event(GenerateReadmeEvent.README_VERIFIED, evidence)

        total_duration = time.time() - start_time
        summary_text = f"Successfully {params.mode}d README.md with {len(sections_gen)} sections."

        result = GenerateReadmeResult(
            project_name=proj_name,
            project_path=root_path,
            readme_path=final_path,
            mode=params.mode,
            sections_generated=sections_gen,
            sections_updated=sections_upd,
            technologies_detected=technologies,
            files_analyzed=files_analyzed,
            changes_summary=summary_text,
            readme_content=md_content,
            verification_status="verified" if is_verified else "failed",
            verification_evidence=evidence,
            execution_duration=total_duration,
            status="preview_ready" if params.mode == "preview" else ("completed" if is_verified else "failed"),
        )

        # 7. Record Operational Memory
        if is_verified and self.memory_service and hasattr(self.memory_service, "store_operational_mission"):
            try:
                self.memory_service.store_operational_mission(
                    user_request=f"Generate README for {proj_name}",
                    goal=root_path,
                    status="completed",
                    capability_usage=["generate_project_readme"],
                    verification_evidence=evidence,
                )
            except Exception as e:
                logger.warning(f"Failed to record generate_project_readme experience in Mission Memory: {e}")

        self._publish_event(GenerateReadmeEvent.CAPABILITY_COMPLETED, result.to_dict())
        logger.info(f"Successfully finished generate_project_readme for '{proj_name}' in {total_duration:.3f}s!")
        return result

    def _publish_event(self, event: GenerateReadmeEvent, data: Dict[str, Any]) -> None:
        if self.bus:
            try:
                self.bus.publish(event.value, data)
            except Exception as e:
                logger.error(f"Failed to publish generate_project_readme event '{event.value}': {e}")
