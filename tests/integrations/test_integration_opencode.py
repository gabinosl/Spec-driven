"""Tests for OpencodeIntegration."""

import os

import yaml

from specify_cli.integrations import get_integration
from specify_cli.integrations.manifest import IntegrationManifest

from .test_integration_base_markdown import MarkdownIntegrationTests


class TestOpencodeIntegration(MarkdownIntegrationTests):
    KEY = "opencode"
    FOLDER = ".opencode/"
    COMMANDS_SUBDIR = "command"
    REGISTRAR_DIR = ".opencode/command"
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


class TestOpencodeSkillsMode:
    KEY = "opencode"

    def test_skills_option_declared(self):
        integration = get_integration(self.KEY)
        opts = integration.options()
        names = [o.name for o in opts]
        assert "--skills" in names
        skills_opt = next(o for o in opts if o.name == "--skills")
        assert skills_opt.is_flag is True
        assert skills_opt.default is False

    def test_skills_mode_creates_skill_md_files(self, tmp_path):
        integration = get_integration(self.KEY)
        manifest = IntegrationManifest(self.KEY, tmp_path)
        created = integration.setup(tmp_path, manifest, parsed_options={"skills": True}, script_type="sh")

        skill_files = [p for p in created if p.name == "SKILL.md"]
        assert skill_files

        skills_dir = tmp_path / ".opencode" / "skills"
        assert skills_dir.is_dir()

        specify_skill = skills_dir / "speckit-specify" / "SKILL.md"
        assert specify_skill.exists()

    def test_skills_mode_does_not_create_md_command_files(self, tmp_path):
        integration = get_integration(self.KEY)
        manifest = IntegrationManifest(self.KEY, tmp_path)
        integration.setup(tmp_path, manifest, parsed_options={"skills": True}, script_type="sh")

        command_dir = tmp_path / ".opencode" / "command"
        md_files = list(command_dir.glob("*.md")) if command_dir.exists() else []
        assert md_files == []

    def test_skills_mode_frontmatter(self, tmp_path):
        integration = get_integration(self.KEY)
        manifest = IntegrationManifest(self.KEY, tmp_path)
        integration.setup(tmp_path, manifest, parsed_options={"skills": True}, script_type="sh")

        skill_path = tmp_path / ".opencode" / "skills" / "speckit-plan" / "SKILL.md"
        assert skill_path.exists()

        content = skill_path.read_text(encoding="utf-8")
        parts = content.split("---", 2)
        parsed = yaml.safe_load(parts[1])

        assert parsed["name"] == "speckit-plan"
        assert "description" in parsed
        assert "compatibility" in parsed
        assert parsed["metadata"]["author"] == "github-spec-kit"

    def test_default_mode_unchanged(self, tmp_path):
        integration = get_integration(self.KEY)
        manifest = IntegrationManifest(self.KEY, tmp_path)
        integration.setup(tmp_path, manifest, script_type="sh")

        command_dir = tmp_path / ".opencode" / "command"
        assert command_dir.is_dir()
        md_files = list(command_dir.glob("*.md"))
        assert md_files

    def test_effective_invoke_separator_skills_mode(self):
        integration = get_integration(self.KEY)
        assert integration.effective_invoke_separator({"skills": True}) == "-"

    def test_effective_invoke_separator_default_mode(self):
        integration = get_integration(self.KEY)
        assert integration.effective_invoke_separator({}) == "."

    def test_skills_mode_flag_set_on_instance(self, tmp_path):
        integration = get_integration(self.KEY)
        manifest = IntegrationManifest(self.KEY, tmp_path)
        integration.setup(tmp_path, manifest, parsed_options={"skills": True}, script_type="sh")
        assert integration._skills_mode is True

    def test_skills_mode_resets_on_default_setup(self, tmp_path):
        integration = get_integration(self.KEY)
        manifest = IntegrationManifest(self.KEY, tmp_path)
        integration.setup(tmp_path, manifest, parsed_options={"skills": True}, script_type="sh")
        assert integration._skills_mode is True

        manifest2 = IntegrationManifest(self.KEY, tmp_path)
        integration.setup(tmp_path, manifest2, script_type="sh")
        assert integration._skills_mode is False

    def test_init_cli_with_skills_option(self, tmp_path):
        from typer.testing import CliRunner
        from specify_cli import app

        project = tmp_path / "opencode-skills"
        project.mkdir()
        old_cwd = os.getcwd()
        try:
            os.chdir(project)
            result = CliRunner().invoke(app, [
                "init", "--here", "--integration", "opencode",
                "--integration-options", "--skills",
                "--script", "sh", "--no-git", "--ignore-agent-tools",
            ], catch_exceptions=False)
        finally:
            os.chdir(old_cwd)

        assert result.exit_code == 0, f"init failed: {result.output}"
        skills_dir = project / ".opencode" / "skills"
        assert skills_dir.is_dir(), "Skills directory was not created"
        plan_skill = skills_dir / "speckit-plan" / "SKILL.md"
        assert plan_skill.exists(), "speckit-plan/SKILL.md not found"
        assert not list((project / ".opencode" / "command").glob("*.md")) if (project / ".opencode" / "command").exists() else True
