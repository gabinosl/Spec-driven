"""opencode integration."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from ..base import MarkdownIntegration
from ..manifest import IntegrationManifest


def _migrate_legacy_command_dir(project_root: Path) -> int:
    """Remove the legacy `.opencode/command` directory.

    Called after setup() has already written canonical files to
    `.opencode/commands/`. The legacy directory only ever contained
    spec-kit-managed files, so it is safe to remove.
    Returns the number of entries that were in the legacy directory.
    """
    legacy = project_root / ".opencode" / "command"
    if not legacy.is_dir():
        return 0
    count = sum(1 for _ in legacy.iterdir())
    shutil.rmtree(legacy)
    return count


class OpencodeIntegration(MarkdownIntegration):
    key = "opencode"
    config = {
        "name": "opencode",
        "folder": ".opencode/",
        "commands_subdir": "commands",
        "install_url": "https://opencode.ai",
        "requires_cli": True,
    }
    registrar_config = {
        "dir": ".opencode/commands",
        "format": "markdown",
        "args": "$ARGUMENTS",
        "extension": ".md",
    }
    context_file = "AGENTS.md"

    def setup(
        self,
        project_root: Path,
        manifest: IntegrationManifest,
        parsed_options: dict[str, Any] | None = None,
        **opts: Any,
    ) -> list[Path]:
        """Install commands and remove any legacy `.opencode/command` directory."""
        created = super().setup(project_root, manifest, parsed_options=parsed_options, **opts)
        _migrate_legacy_command_dir(project_root)
        return created

    def build_exec_args(
        self,
        prompt: str,
        *,
        model: str | None = None,
        output_json: bool = True,
    ) -> list[str] | None:
        args = [self.key, "run"]

        message = prompt
        if prompt.startswith("/"):
            command, _, remainder = prompt[1:].partition(" ")
            if command:
                args.extend(["--command", command])
                message = remainder

        if model:
            args.extend(["-m", model])
        if output_json:
            args.extend(["--format", "json"])
        if message:
            args.append(message)
        return args
