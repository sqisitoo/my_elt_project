from plugins.common.config import settings


def build_dbt_command(subcommand: str, *, select: str = "", exclude: str = "") -> str:
    # Values are rendered into the command at DAG parse time, not expanded by bash at
    # task run time. `select` / `exclude` are keyword-only: both are node selectors of the
    # same type, so a positional call could silently swap them.
    dbt = settings.dbt
    parts = [
        dbt.bin_path,
        subcommand,
        f"--project-dir {dbt.project_dir}",
        f"--profiles-dir {dbt.profiles_dir}",
        f"--target {dbt.target}",
    ]
    if select:
        parts.append(f"--select {select}")
    if exclude:
        parts.append(f"--exclude {exclude}")
    return " ".join(str(p) for p in parts)
