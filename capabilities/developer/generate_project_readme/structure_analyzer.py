import logging
import os
from typing import List

logger = logging.getLogger("AURA.Capabilities.GenerateReadme.StructureAnalyzer")


class StructureAnalyzer:
    def generate_project_tree(self, root_path: str, max_depth: int = 2) -> str:
        root_path = os.path.abspath(root_path)
        base_name = os.path.basename(root_path)
        ignore_dirs = {
            "node_modules", ".git", ".next", "dist", "build", ".venv", "venv",
            "__pycache__", ".idea", ".vscode", ".gemini", "coverage", ".turbo"
        }

        tree_lines: List[str] = [f"{base_name}/"]

        try:
            for item in sorted(os.listdir(root_path)):
                if item.startswith(".") and item not in (".env.example", ".env.template"):
                    continue
                if item in ignore_dirs:
                    continue

                full_p = os.path.join(root_path, item)
                if os.path.isdir(full_p):
                    tree_lines.append(f"├── {item}/")
                    if max_depth >= 2:
                        try:
                            sub_items = [
                                s for s in sorted(os.listdir(full_p))
                                if not s.startswith(".") and s not in ignore_dirs
                            ][:5]
                            for idx, sub in enumerate(sub_items):
                                prefix = "└──" if idx == len(sub_items) - 1 else "├──"
                                sub_full = os.path.join(full_p, sub)
                                sub_suffix = "/" if os.path.isdir(sub_full) else ""
                                tree_lines.append(f"│   {prefix} {sub}{sub_suffix}")
                        except Exception:
                            pass
                else:
                    tree_lines.append(f"├── {item}")
        except Exception:
            pass

        return "\n".join(tree_lines)
