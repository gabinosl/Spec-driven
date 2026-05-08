"""Tests for OpencodeIntegration."""

from specify_cli.integrations import get_integration
from specify_cli.integrations.manifest import IntegrationManifest
from specify_cli.integrations.opencode import _migrate_legacy_command_dir

from .test_integration_base_markdown import MarkdownIntegrationTests


class TestOpencodeIntegration(MarkdownIntegrationTests):
    KEY = "opencode"
    FOLDER = ".opencode/"
    COMMANDS_SUBDIR = "commands"
    REGISTRAR_DIR = ".opencode/commands"
    CONTEXT_FILE = "AGENTS.md"

    def test_build_exec_args_uses_run_command_dispatch(self):
        integration = get_integration(self.KEY)

        args = integration.build_exec_args(
            "/speckit.specify build a login page",
            output_json=False,
        )

        assert args == [
            "opencode",
            "run",
            "--command",
            "speckit.specify",
            "build a login page",
        ]
        assert "-p" not in args
        assert "--output-format" not in args

    def test_build_exec_args_maps_model_and_json_flags(self):
        integration = get_integration(self.KEY)

        args = integration.build_exec_args(
            "/speckit.plan add OAuth",
            model="anthropic/claude-sonnet-4",
            output_json=True,
        )

        assert args == [
            "opencode",
            "run",
            "--command",
            "speckit.plan",
            "-m",
            "anthropic/claude-sonnet-4",
            "--format",
            "json",
            "add OAuth",
        ]

    def test_build_exec_args_keeps_plain_prompt_dispatch(self):
        integration = get_integration(self.KEY)

        args = integration.build_exec_args("explain this repository", output_json=False)

        assert args == ["opencode", "run", "explain this repository"]


class TestOpencodeCommandMigration:
    """Test legacy .opencode/command → .opencode/commands migration."""

    def test_removes_legacy_command_dir(self, tmp_path):
        legacy = tmp_path / ".opencode" / "command"
        legacy.mkdir(parents=True)
        (legacy / "speckit.specify.md").write_text("old content")

        removed = _migrate_legacy_command_dir(tmp_path)

        assert removed == 1
        assert not legacy.exists()

    def test_no_op_when_no_legacy_dir(self, tmp_path):
        removed = _migrate_legacy_command_dir(tmp_path)
        assert removed == 0

    def test_setup_removes_legacy_dir(self, tmp_path):
        """OpencodeIntegration.setup() cleans up legacy .opencode/command/."""
        legacy = tmp_path / ".opencode" / "command"
        legacy.mkdir(parents=True)
        (legacy / "speckit.specify.md").write_text("old content")

        i = get_integration("opencode")
        m = IntegrationManifest("opencode", tmp_path)
        i.setup(tmp_path, m)

        assert not legacy.exists()
        assert (tmp_path / ".opencode" / "commands").is_dir()
