# AGENTS.md

## Project Purpose

Local study environment for Spark + Jupyter + Postgres + Hive Metastore + Hue.

The main user workflow is:
- start the Docker Compose stack
- open JupyterLab
- run PySpark code from `notebooks/`
- read source data from `data/`
- write derived artifacts back to `data/`

## Current Architecture

- `spark-master` and `spark-worker` use `apache/spark:3.5.0-scala2.12-java11-python3-r-ubuntu`
- `jupyter` is a custom image built from `docker/jupyter/Dockerfile`
- the custom Jupyter image is intentionally based on the same Spark image/version as the cluster
- `postgres` is used for Hive metastore storage
- `hive-metastore` uses `apache/hive:3.1.3` and runs as `linux/amd64`
- `hive-server2` uses `apache/hive:3.1.3`, depends on `hive-metastore`, and is the SQL endpoint for UI clients
- `hue` uses `gethue/hue:4.11.0`, runs as `linux/amd64`, and connects to Hive through `hive-server2`
- the default Docker network is named `hadoop-study-net` to keep Hive-advertised hostnames RFC-valid, and Hive-related containers use explicit hyphenated `container_name` values for the same reason
- `notebooks/2nd-task.ipynb` is the Hive integration notebook

## Critical Invariants

- Do not switch Jupyter back to `jupyter/pyspark-notebook:latest`
- Keep Spark version aligned between `spark-master`, `spark-worker`, and the base image in `docker/jupyter/Dockerfile`
- Keep `PYTHONPATH` in `docker/jupyter/Dockerfile` pointing to `/opt/spark/python` and the bundled `py4j` zip, otherwise `import pyspark` breaks
- Keep `./data` mounted in all Spark/Jupyter/HiveServer2 containers for both paths:
  - `/home/jovyan/work/data`
  - `/home/jovyan/data`
- These duplicate mounts are intentional because existing notebook code uses both path styles
- Keep Hive warehouse aligned on `/opt/hive/data/warehouse` across Spark, Jupyter, Hive Metastore, and HiveServer2, backed by the shared host path `./data/warehouse`; managed Hive tables fail if this path is not shared and writable from every relevant container
- Keep Postgres configured for `md5` auth in this stack; Hive 3.1.3 failed against Postgres SCRAM auth with `The authentication type 10 is not supported`
- Keep Hive metastore reachable on `hive-metastore:9083`; the Hive notebook assumes this service name and port
- Keep `hive-metastore` startup idempotent: it must skip `initSchema` when the schema already exists, otherwise restarts fail with `relation ... already exists`
- Keep `hive-server2` pointed at `thrift://hive-metastore:9083` and the shared warehouse path `/opt/hive/data/warehouse`; Hue depends on that SQL endpoint rather than talking to the metastore directly
- Keep the Docker network name and Hive-related container names/hostnames free of underscores; HiveServer2 can fail with `URISyntaxException` if the metastore advertises a hostname like `...hadoop_study_default...` or `hadoop_study-hive-metastore-1...`
- Keep Hue's override config mounted from `docker/hue/hue-overrides.ini`; it pins the Hive connection to `hive-server2:10000` and stores the local UI database under the `hue_data` volume
- In `notebooks/2nd-task.ipynb`, always recreate the `SparkSession` when rerunning the bootstrap cell; reusing a stale session after container restarts causes Hive metastore errors like `Cannot write to null outputStream`
- Do not rely on a bare TCP check for Hive readiness in `notebooks/2nd-task.ipynb`; after creating the SparkSession, warm up Hive with real metastore queries and keep elevated metastore retry settings because the service can accept TCP before it is stable for partition RPCs
- In `notebooks/2nd-task.ipynb`, drop and recreate the `transactions` table on each run instead of relying on `CREATE TABLE IF NOT EXISTS`; failed partitioned writes can leave Hive metadata in a bad state for later inserts
- In `notebooks/2nd-task.ipynb`, writing a very wide synthetic table of random `double` columns to Parquet can OOM the standalone executor if dictionary encoding is left on; repartition first and disable Parquet dictionary encoding for that write path
- In `notebooks/2nd-task.ipynb`, after writing `fact_table` and `dim_table` parquet datasets, explicitly recreate the SQL tables before running the final join benchmark; the last cell expects Hive tables named `fact_table` and `dim_table`, not just files on disk
- In the synthetic join benchmark of `notebooks/2nd-task.ipynb`, keep `dim_id` as `BIGINT` in both parquet data and external table DDL; using `INT` for the Hive tables caused Spark parquet reads to fail with `Expected: int, Found: INT64`
- `notebooks/2nd-task.ipynb` now includes an optional skew-preparation cell that builds `fact_skew` by forcing a large fraction of rows onto one hot `dim_id`; keep the skew key typed as `BIGINT` to match the rest of the benchmark
- The skew benchmark in `notebooks/2nd-task.ipynb` now persists `fact_skew` as `/home/jovyan/data/fact_table_skew`, recreates external table `fact_table_skew`, and includes a `skew` join entry in `tests_sql`; keep these three steps in order so `Run All` remains reproducible
- If an agent changes repository behavior, architecture, setup, commands, paths, versions, or important workflow assumptions, it must update `AGENTS.md` in the same task
- If an agent discovers important repository facts during code reading or debugging that would help a future agent load context correctly, it should add or refresh that knowledge in `AGENTS.md`

## Important Files

- `docker-compose.yml`: main environment definition
- `docker/jupyter/Dockerfile`: pinned Jupyter image with Spark-compatible Python setup
- `notebooks/1st-task.ipynb`: main notebook for interactive work
- `notebooks/1st-task.py`: script version of the notebook logic
- `data/transactions.json`: sample input data

## Known Past Failures

- Spark image mismatch between Jupyter and cluster caused `InvalidClassException`
- Missing `PYTHONPATH` in Jupyter caused `ModuleNotFoundError: No module named 'pyspark'`
- Missing shared `data/` mounts in Spark worker caused file read/write failures for Spark executors
- Writing parquet to `/home/jovyan/data/...` failed until that path was mounted into Spark containers too
- Hive metastore initialization failed until Postgres was switched from SCRAM to `md5`
- Spark + Hive notebook initially failed because `hive.metastore.uris` was set as a generic config and because metastore was not ready yet
- Hive `INSERT OVERWRITE TABLE` for managed tables failed until Spark, Jupyter, and Hive shared the writable warehouse path `/opt/hive/data/warehouse`
- `hive-metastore` crashed on restart until its startup stopped re-running `schematool -initSchema` against an already initialized Postgres database
- Reusing an old notebook `SparkSession` after restarting Docker services caused metastore RPC failures until the bootstrap cell was changed to stop and recreate the session
- Even after full stack restarts, the first notebook app could hit `Cannot write to null outputStream` on partition RPCs if it queried Hive too soon; a Spark-level warm-up plus higher metastore retry counts made startup more reliable
- The `transactions` table could remain troublesome after failed `INSERT OVERWRITE`; recreating it per run is more reliable than reusing existing Hive partition metadata
- Writing `wide_table` with `spark.range(1_000_000)` plus 200 `rand()`-based `double` columns to Parquet failed with `java.lang.OutOfMemoryError: Java heap space` inside Parquet dictionary writers; disabling dictionary encoding and using more partitions makes the write reliable on the current 1 GiB executor setup
- The final SQL experiment in `notebooks/2nd-task.ipynb` failed with `[TABLE_OR_VIEW_NOT_FOUND]` until the notebook recreated external Hive tables over `/home/jovyan/data/fact_table` and `/home/jovyan/data/dim_table`; writing parquet alone is not enough
- The synthetic `dim_table` experiment later failed with `Parquet column cannot be converted ... Expected: int, Found: INT64`; Spark's parquet files used `BIGINT`/`INT64` for `dim_id`, so both dataset generation and external-table DDL should use `BIGINT`
- Hue initially could not open Hive sessions because HiveServer2 received the metastore URI as an auto-generated Docker FQDN containing underscores from the Compose project/network naming; using a hyphenated network name plus explicit hyphenated container names avoids the `Illegal character in hostname` failure

## Standard Commands

Start or rebuild the full environment:

```bash
docker compose up -d --build
```

Rebuild only Jupyter after Dockerfile changes:

```bash
docker compose build jupyter
docker compose up -d jupyter
```

Bring up or refresh the Hive UI services:

```bash
docker compose up -d hive-server2 hue
```

Restart Spark services after compose volume/image changes:

```bash
docker compose up -d --force-recreate spark-master spark-worker
```

Inspect service state:

```bash
docker compose ps
docker compose logs --tail=200 jupyter
docker compose logs --tail=200 spark-master spark-worker
docker compose logs --tail=200 hive-metastore hive-server2 hue
```

## Notebook Expectations

- JupyterLab is served at `http://127.0.0.1:8888/lab`
- Hue is served at `http://127.0.0.1:8889`
- Jupyter authentication is intentionally disabled for local development
- Hue uses its own local login flow on `http://127.0.0.1:8889`; on first launch, create the initial admin user there
- If notebook behavior looks stale after infra changes, restart the kernel before re-running cells

## Repository Notes

- `data/` is gitignored, so generated parquet output is expected to stay untracked
- `.ipynb_checkpoints/` may exist and can usually be ignored unless notebook recovery is needed
- If working on Hive integration, prefer `spark.hadoop.hive.metastore.uris` over plain `hive.metastore.uris`
