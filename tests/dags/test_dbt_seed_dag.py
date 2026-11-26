import pytest
from airflow.models import DagBag

DAGS_FOLDER = "dags"
DAG_ID = "dbt_seed_dag"
# The daily DAGs build with this exclusion; this DAG is the only writer of what it excludes.
SEED_EXCLUDE = "tag:seed_layer"


@pytest.fixture(scope="module")
def dag_bag():
    """Load DAGs once per module; module scope avoids repeated filesystem parsing."""
    return DagBag(dag_folder=DAGS_FOLDER)


@pytest.fixture(scope="module")
def seed_dag(dag_bag):
    """Retrieve the target DAG from the loaded DagBag."""
    return dag_bag.dags.get(DAG_ID)


def test_seed_dag_exists(seed_dag):
    """Fail fast with a clear signal if the DAG was not registered in DagBag."""
    assert seed_dag is not None


def test_seed_dag_loadings_no_import_errors(dag_bag):
    """DagBag should import every DAG module in the folder without import-time errors."""
    assert len(dag_bag.import_errors) == 0


def test_seed_dag_is_manual_only(seed_dag):
    """A schedule would reintroduce the race with the daily DAGs and the empty-table window."""
    assert seed_dag.schedule is None


def test_seed_dag_tasks_exist(seed_dag):
    """Keep the expected task set explicit so accidental task graph changes are visible."""
    assert set(seed_dag.task_ids) == {"run_dbt_seed"}


def test_seed_task_runs_dbt_seed(seed_dag):
    """The subcommand right after the dbt binary must be `seed`, not e.g. `build` or `run`."""
    cmd = seed_dag.get_task("run_dbt_seed").bash_command
    assert cmd.split()[1] == "seed"



def test_seed_task_does_not_exclude_seed_layer(seed_dag):
    """The daily DAGs exclude the seeds; if this DAG excluded them too, nothing would load them."""
    cmd = seed_dag.get_task("run_dbt_seed").bash_command
    assert f"--exclude {SEED_EXCLUDE}" not in cmd


def test_seed_dag_allows_one_active_run(seed_dag):
    """Two concurrent seed runs would reload the same table and share dbt's target/."""
    assert seed_dag.max_active_runs == 1
