# AGENTS.md

## Project Purpose

Local study environment for Spark + Jupyter + Postgres + Hive Metastore.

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

## Critical Invariants

- Do not switch Jupyter back to `jupyter/pyspark-notebook:latest`
- Keep Spark version aligned between `spark-master`, `spark-worker`, and the base image in `docker/jupyter/Dockerfile`
- Keep `PYTHONPATH` in `docker/jupyter/Dockerfile` pointing to `/opt/spark/python` and the bundled `py4j` zip, otherwise `import pyspark` breaks
- Keep `./data` mounted in all Spark/Jupyter containers for both paths:
  - `/home/jovyan/work/data`
  - `/home/jovyan/data`
- These duplicate mounts are intentional because existing notebook code uses both path styles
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

Restart Spark services after compose volume/image changes:

```bash
docker compose up -d --force-recreate spark-master spark-worker
```

Inspect service state:

```bash
docker compose ps
docker compose logs --tail=200 jupyter
docker compose logs --tail=200 spark-master spark-worker
```

## Notebook Expectations

- JupyterLab is served at `http://127.0.0.1:8888/lab`
- Authentication is intentionally disabled for local development
- If notebook behavior looks stale after infra changes, restart the kernel before re-running cells

## Repository Notes

- `data/` is gitignored, so generated parquet output is expected to stay untracked
- `.ipynb_checkpoints/` may exist and can usually be ignored unless notebook recovery is needed
