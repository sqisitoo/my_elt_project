import pytest

from plugins.common.config import settings
from plugins.common.utils.dbt import build_dbt_command


@pytest.mark.parametrize("subcommand", ["build", "source freshness", "test", "run"])
def test_build_dbt_command_uses_configured_dbt(subcommand):
    cmd = build_dbt_command(subcommand)

    assert cmd.startswith(f"{settings.dbt.bin_path} {subcommand} ")
    assert f"--project-dir {settings.dbt.project_dir}" in cmd
    assert f"--profiles-dir {settings.dbt.profiles_dir}" in cmd
    assert f"--target {settings.dbt.target}" in cmd


def test_build_dbt_command_includes_subcommand():
    assert "build" in build_dbt_command("build")
    assert "source freshness" in build_dbt_command("source freshness")


def test_build_dbt_command_includes_select():
    assert "--select model_name" in build_dbt_command("build", select="model_name")


def test_build_dbt_command_includes_exclude():
    assert "--exclude tag:seed_layer" in build_dbt_command("build", exclude="tag:seed_layer")


def test_build_dbt_command_omits_empty_selectors():
    cmd = build_dbt_command("build")

    assert "--select" not in cmd
    assert "--exclude" not in cmd
    assert cmd == cmd.strip()


def test_build_dbt_command_selectors_are_keyword_only():
    with pytest.raises(TypeError):
        build_dbt_command("build", "model_name")  # type: ignore[misc]
