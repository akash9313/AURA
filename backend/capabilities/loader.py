"""
Capability Loader Engine.
Auto-discovers and registers built-in AURA capabilities and external module capability definitions.
"""

import logging
from typing import List

from capabilities.models import Capability, CapabilityCategory
from capabilities.registry import CapabilityRegistry

logger = logging.getLogger("AURA.Capabilities.Loader")

# Built-in Standard Capabilities specified in requirements
BUILTIN_CAPABILITIES: List[Capability] = [
    Capability(
        capability_id="open_application",
        name="Open Application",
        description="Launches a desktop application by executable name or path",
        category=CapabilityCategory.APPLICATION,
        aliases=["launch_app", "run_app"],
    ),
    Capability(
        capability_id="browse_web",
        name="Browse Web",
        description="Navigates to a URL in the browser DOM engine",
        category=CapabilityCategory.BROWSER,
        aliases=["open_url", "navigate_browser"],
    ),
    Capability(
        capability_id="search_web",
        name="Search Web",
        description="Performs a web search for a query string",
        category=CapabilityCategory.BROWSER,
        aliases=["google_search", "web_search"],
    ),
    Capability(
        capability_id="click_button",
        name="Click Button",
        description="Clicks an interactive button or UI control element",
        category=CapabilityCategory.APPLICATION,
        aliases=["click_element", "press_button"],
    ),
    Capability(
        capability_id="read_pdf",
        name="Read PDF",
        description="Extracts text content from a PDF document",
        category=CapabilityCategory.DOCUMENT,
        aliases=["parse_pdf", "extract_pdf_text"],
    ),
    Capability(
        capability_id="write_file",
        name="Write File",
        description="Writes content or code to a file on disk",
        category=CapabilityCategory.FILESYSTEM,
        aliases=["create_file", "save_file"],
    ),
    Capability(
        capability_id="copy_text",
        name="Copy Text",
        description="Copies text snippet to the system clipboard",
        category=CapabilityCategory.SYSTEM,
        aliases=["clipboard_copy"],
    ),
    Capability(
        capability_id="summarize_document",
        name="Summarize Document",
        description="Summarizes text document using LLM cognitive engine",
        category=CapabilityCategory.REASONING,
        aliases=["summarize_text"],
    ),
    Capability(
        capability_id="answer_question",
        name="Answer Question",
        description="Generates answer to user question based on knowledge base",
        category=CapabilityCategory.REASONING,
        aliases=["ask_ai"],
    ),
    Capability(
        capability_id="create_project",
        name="Create Project",
        description="Initializes project workspace or template codebase",
        category=CapabilityCategory.TERMINAL,
        aliases=["init_project", "scaffold_app"],
    ),
    Capability(
        capability_id="create_nextjs_project",
        name="Create Next.js Project",
        description="Creates, scaffolds, installs dependencies, launches VS Code, and starts dev server for a Next.js project",
        category=CapabilityCategory.TERMINAL,
        aliases=["create_next_app", "nextjs_project", "scaffold_nextjs"],
    ),
    Capability(
        capability_id="open_existing_project",
        name="Open Existing Project",
        description="Locates an existing software project, detects tech stack, launches host editor, and verifies workspace",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.APPLICATION,
        aliases=["open_project", "launch_workspace", "open_repo"],
    ),
    Capability(
        capability_id="run_project",
        name="Run Project",
        description="Executes project development servers and apps with command resolution, output monitoring, and readiness verification",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["start_project", "run_dev_server", "launch_app_server"],
    ),
    Capability(
        capability_id="debug_project",
        name="Debug Project",
        description="Diagnoses and repairs development and runtime errors across software projects using structured diagnostic pipeline",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.REASONING,
        aliases=["fix_project", "diagnose_error", "repair_code"],
    ),
    Capability(
        capability_id="install_project_dependency",
        name="Install Project Dependency",
        description="Safely installs software project dependencies across npm, yarn, pnpm, bun, pip, poetry, uv, and flutter",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["install_package", "add_dependency", "install_dep"],
    ),
    Capability(
        capability_id="git_commit_changes",
        name="Git Commit Changes",
        description="Inspects status, analyzes diffs, checks sensitive files, stages changes, and creates Git commits",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["git_commit", "commit_changes", "save_git"],
    ),
    Capability(
        capability_id="git_push_changes",
        name="Git Push Changes",
        description="Safely pushes committed Git changes to configured remote repository with credential sanitization and verification",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["git_push", "push_changes", "push_git"],
    ),
    Capability(
        capability_id="deploy_project",
        name="Deploy Project",
        description="Validates environment, runs local builds, deploys software project to Vercel/cloud providers, and verifies reachability",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["deploy", "publish_project", "vercel_deploy"],
    ),
    Capability(
        capability_id="generate_project_readme",
        name="Generate Project README",
        description="Inspects software project manifests and structure to generate or update evidence-based README.md documentation",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["generate_readme", "create_readme", "update_readme", "document_project"],
    ),
    Capability(
        capability_id="generate_code_changes",
        name="Generate Code Changes",
        description="Analyzes project architecture, plans code changes, generates patches safely with backup checkpoints, and verifies behavior",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["code_changes", "implement_feature", "modify_code", "generate_code"],
    ),
    Capability(
        capability_id="review_code_changes",
        name="Review Code Changes",
        description="Performs read-only code reviews, security vulnerability scanning, secret token redaction, static AST correctness checks, and release readiness assessment",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["review_code", "code_review", "audit_changes", "check_bugs"],
    ),
    Capability(
        capability_id="run_project_tests",
        name="Run Project Tests",
        description="Discovers project test configurations, executes test commands asynchronously, parses results, and extracts failure details",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["run_tests", "test_project", "check_tests", "execute_tests"],
    ),
    Capability(
        capability_id="project_health_check",
        name="Project Health Check",
        description="Performs read-only comprehensive health assessments across dependencies, configuration, environment variables, Git state, unit tests, security, and deployment readiness",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["health_check", "project_health", "check_health", "audit_project"],
    ),
    Capability(
        capability_id="project_snapshot_restore",
        name="Project Snapshot Restore",
        description="Provides safe git checkpoints and project filesystem snapshot creation, conflict detection, safe restoration, and empirical verification",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["snapshot_project", "restore_project", "create_checkpoint", "restore_snapshot"],
    ),
    Capability(
        capability_id="audit_project_dependencies",
        name="Audit Project Dependencies",
        description="Analyzes project dependency configurations across ecosystems, identifying missing, unused, conflicting, and vulnerable dependencies in a read-only manner",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["audit_dependencies", "check_dependencies", "dependency_audit", "inspect_dependencies"],
    ),
    Capability(
        capability_id="automated_code_fix_loop",
        name="Automated Code Fix Loop",
        description="Orchestrates a bounded autonomous development loop diagnosing and repairing project failures via health checks, test runner, debugging, snapshotting, patch application, code review, and safe rollbacks",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["code_fix_loop", "fix_errors", "auto_repair", "fix_tests"],
    ),
    Capability(
        capability_id="autonomous_development_mission",
        name="Autonomous Development Mission",
        description="Master Developer Mission Orchestrator executing complete software-development missions from natural-language requests by coordinating existing developer capabilities",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["dev_mission", "development_mission", "run_mission", "autonomous_mission"],
    ),
    Capability(
        capability_id="git_branch_management",
        name="Git Branch Management",
        description="Provides safe local Git branch creation, listing, switching, deletion, and status inspection with strict dirty worktree protection and protected branch guards",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["branch_management", "manage_branches", "git_branch", "switch_branch", "create_branch"],
    ),
    Capability(
        capability_id="analyze_git_changes",
        name="Analyze Git Changes",
        description="Provides structured, read-only analysis of Git working tree, staged, unstaged, and commit diffs with file classification, secret scanning, and risk assessment",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["analyze_changes", "git_diff_analysis", "inspect_changes", "git_status_analysis"],
    ),
    Capability(
        capability_id="generate_release_notes",
        name="Generate Release Notes",
        description="Generates accurate, evidence-based release notes and changelogs from verified Git commit history and file diffs",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["release_notes", "generate_changelog", "make_release_notes", "create_release_notes"],
    ),
    Capability(
        capability_id="prepare_release",
        name="Prepare Release",
        description="Prepares software project release candidate with semver determination, test validation, review inspection, health check, and release notes without publishing or deploying",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["release_candidate", "prep_release", "make_release_candidate", "release_preparation"],
    ),
    Capability(
        capability_id="publish_release",
        name="Publish Release",
        description="Publishes an already validated release candidate to remote providers (GitHub Releases) with candidate validation, tag verification, artifact uploading, and URL verification",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["publish_release_candidate", "create_github_release", "publish_candidate", "release_publisher"],
    ),
    Capability(
        capability_id="release_recovery",
        name="Release Recovery",
        description="Provides controlled recovery workflows for published releases (deployment rollback, revert commit, snapshot restoration) with database safety guards and verification",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["rollback_release", "recover_release", "rollback_deployment", "revert_release"],
    ),
    Capability(
        capability_id="production_monitor",
        name="Production Monitor",
        description="Observes deployed application health via HTTP health checks, failure detection, incident response, deployment correlation, and structured recovery recommendations",
        category=CapabilityCategory.DEVELOPER if hasattr(CapabilityCategory, "DEVELOPER") else CapabilityCategory.TERMINAL,
        aliases=["monitor_deployment", "watch_production", "check_deployment_health", "http_monitor"],
    ),
    Capability(
        capability_id="incident_management",
        name="Incident Management",
        description="Orchestrates production incident creation, evidence collection, investigation, severity escalation, recovery recommendation, resolution verification, and closure",
        category=CapabilityCategory.SYSTEM if hasattr(CapabilityCategory, "SYSTEM") else CapabilityCategory.REASONING,
        aliases=["manage_incidents", "incident_response", "investigate_outage", "incident_control"],
    ),
    Capability(
        capability_id="observability_dashboard",
        name="Observability Dashboard",
        description="Provides a unified read-only operational overview aggregating projects, environments, deployments, releases, incidents, health checks, tests, git state, and alerts",
        category=CapabilityCategory.SYSTEM if hasattr(CapabilityCategory, "SYSTEM") else CapabilityCategory.REASONING,
        aliases=["operational_dashboard", "project_status", "system_overview", "production_dashboard", "observability"],
    ),
    Capability(
        capability_id="project_registry",
        name="Project Registry",
        description="Provides a persistent, structured registry of projects known to AURA, mapping projects to local filesystem, Git repository, environments, deployments, releases, monitoring, and incidents",
        category=CapabilityCategory.SYSTEM if hasattr(CapabilityCategory, "SYSTEM") else CapabilityCategory.REASONING,
        aliases=["register_project", "project_store", "manage_projects", "project_identity"],
    ),
    Capability(
        capability_id="run_terminal_command",
        name="Run Terminal Command",
        description="Executes shell or terminal command line in subprocess",
        category=CapabilityCategory.TERMINAL,
        aliases=["run_command", "exec_cmd"],
    ),
]


class CapabilityLoader:
    """
    Discovers and registers capabilities into the registry.
    """

    def __init__(self, registry: CapabilityRegistry):
        self.registry = registry

    def load_builtins(self) -> int:
        """
        Load standard built-in capabilities.

        Returns:
            Number of capabilities registered.
        """
        count = 0
        for cap in BUILTIN_CAPABILITIES:
            if self.registry.register(cap):
                count += 1
        logger.info(f"Loaded {count} built-in capabilities into registry")
        return count
