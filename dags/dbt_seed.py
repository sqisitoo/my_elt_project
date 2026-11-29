from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag

from plugins.common.utils.dbt import build_dbt_command


# max_active_runs=1: two concurrent `dbt seed` runs would truncate and reload the same table
# and share `target/`, so a double-click on "Trigger" must queue, not race.
@dag(dag_id="dbt_seed_dag", schedule=None, max_active_runs=1)
def dbt_seed():
    """
    Manual DAG that loads the dbt seeds (``tag:seed_layer``, today only ``cities_config``).

    The daily DAGs build with ``--exclude tag:seed_layer``, so this DAG is the only thing
    that writes the seed tables. That removes the two-DAG race on the seed, but it also
    means nothing keeps the seed table in step with ``cities_config.csv`` automatically.

    When to run it:
        1. **Bootstrap.** On an empty warehouse, run this DAG once before the first run of
           ``weather_snowflake_dag`` / ``air_pollution_snowflake_dag``. Their builds select
           ``stg_internal__locations``, which reads the seed table; until it exists the
           build fails.
        2. **After any change to ``cities_config.csv``.** ``get_cities_config`` in the daily
           DAGs reads the CSV directly, while ``dim_location`` reads the seed table. If a
           city is added to the CSV and this DAG is not run, the extract already loads the
           new city, but ``dim_location`` does not know it: its rows get a NULL
           ``location_id`` after the LEFT JOIN, and ``not_null`` on the marts fails every
           day until this DAG is run. The failure is loud, not silent, but it is a manual
           step.
        3. **Only while the daily DAGs are not running.** ``dbt seed`` reloads the table in
           place, so for the duration of the reload it can be empty. The staging and
           ``dim_location`` views read it live, and a daily build that runs inside that
           window sees zero locations.
    """

    BashOperator(task_id="run_dbt_seed", bash_command=build_dbt_command("seed"))


dbt_seed()
