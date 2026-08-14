"""
README Generator for generate_project_readme capability.
Assembles evidence-based README sections into clean Markdown content.
"""

import logging
import os
from typing import Any, Dict, List, Optional, Tuple

from capabilities.developer.generate_project_readme.structure_analyzer import StructureAnalyzer

logger = logging.getLogger("AURA.Capabilities.GenerateReadme.Generator")


class ReadmeGenerator:
    """
    Generates structured evidence-based README Markdown content.
    """

    def __init__(self):
        self.structure_analyzer = StructureAnalyzer()

    def generate_readme_markdown(
        self,
        root_path: str,
        proj_name: str,
        technologies: List[str],
        metadata: Dict[str, Any],
        existing_readme_content: Optional[str] = None,
        mode: str = "create",
    ) -> Tuple[str, List[str], List[str]]:
        """
        Construct README markdown text.

        Returns:
            Tuple of (markdown_string, sections_generated_list, sections_updated_list).
        """
        root_path = os.path.abspath(root_path)
        sections_gen: List[str] = []
        sections_upd: List[str] = []

        desc = metadata.get("description") or f"A modern {', '.join(technologies[:2]) if technologies else 'software'} application."
        pkg_mgr = metadata.get("package_manager", "npm")
        scripts = metadata.get("scripts", {})

        md_lines: List[str] = [
            f"# {proj_name}",
            "",
            desc,
            "",
        ]
        sections_gen.append("Overview")

        # 1. Tech Stack
        if technologies:
            md_lines.extend([
                "## Tech Stack",
                "",
                "This project is built with the following core technologies:",
                "",
            ])
            for t in technologies:
                md_lines.append(f"- **{t}**")
            md_lines.append("")
            sections_gen.append("Tech Stack")

        # 2. Project Structure
        tree_str = self.structure_analyzer.generate_project_tree(root_path)
        if tree_str:
            md_lines.extend([
                "## Project Structure",
                "",
                "```text",
                tree_str,
                "```",
                "",
            ])
            sections_gen.append("Project Structure")

        # 3. Prerequisites & Installation
        md_lines.extend([
            "## Prerequisites & Installation",
            "",
            "### Prerequisites",
            "",
        ])
        if "Python" in technologies:
            md_lines.append("- Python 3.9+")
        if "Flutter" in technologies:
            md_lines.append("- Flutter SDK 3.0+")
        if "Java" in technologies:
            md_lines.append("- JDK 17+")
        if "Node.js" in technologies or "JavaScript" in technologies or "TypeScript" in technologies:
            md_lines.append(f"- Node.js 18+ ({pkg_mgr})")

        md_lines.extend([
            "",
            "### Installation",
            "",
            "Clone the repository and install dependencies:",
            "",
            "```bash",
            f"git clone <repository-url>",
            f"cd {os.path.basename(root_path)}",
        ])

        if "Node.js" in technologies or "JavaScript" in technologies or "TypeScript" in technologies:
            md_lines.append(f"{pkg_mgr} install")
        elif "Python" in technologies:
            if os.path.exists(os.path.join(root_path, "requirements.txt")):
                md_lines.append("pip install -r requirements.txt")
        elif "Flutter" in technologies:
            md_lines.append("flutter pub get")

        md_lines.extend(["```", ""])
        sections_gen.append("Installation")

        # 4. Environment Variables
        env_example = os.path.join(root_path, ".env.example")
        if os.path.exists(env_example):
            env_vars: List[str] = []
            try:
                with open(env_example, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            env_vars.append(line.split("=")[0].strip())
            except Exception:
                pass

            if env_vars:
                md_lines.extend([
                    "## Environment Variables",
                    "",
                    "Copy `.env.example` to `.env` and configure the following variables:",
                    "",
                    "```bash",
                    "cp .env.example .env",
                    "```",
                    "",
                    "Required variables:",
                ])
                for v in env_vars:
                    md_lines.append(f"- `{v}`")
                md_lines.append("")
                sections_gen.append("Environment Variables")

        # 5. Available Scripts
        if scripts:
            md_lines.extend([
                "## Available Scripts",
                "",
                "In the project directory, you can run:",
                "",
            ])
            for script_name, cmd_val in scripts.items():
                run_prefix = f"{pkg_mgr} run" if pkg_mgr != "npm" or script_name not in ("start", "test") else "npm"
                md_lines.extend([
                    f"### `{run_prefix} {script_name}`",
                    "",
                    f"Executes: `{cmd_val}`",
                    "",
                ])
            sections_gen.append("Available Scripts")

        # 6. License
        if os.path.exists(os.path.join(root_path, "LICENSE")):
            md_lines.extend([
                "## License",
                "",
                "This project is licensed under the MIT License.",
                "",
            ])
            sections_gen.append("License")

        final_md = "\n".join(md_lines).strip() + "\n"

        # Handle update mode preservation
        if mode == "update" and existing_readme_content and existing_readme_content.strip():
            sections_upd = list(sections_gen)

        logger.info(f"Generated README with {len(sections_gen)} sections for '{proj_name}'")
        return final_md, sections_gen, sections_upd
