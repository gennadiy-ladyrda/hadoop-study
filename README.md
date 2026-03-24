# hadoop_study

Local учебная среда для Spark standalone, JupyterLab, Postgres и Hive Metastore.

## Quick Start

```bash
docker compose up -d --build
```

После старта открой:

```text
http://127.0.0.1:8888/lab
```

## Main Workflow

- входные данные лежат в `data/`
- ноутбуки лежат в `notebooks/`
- основной ноутбук: `notebooks/1st-task.ipynb`
- основной пример данных: `data/transactions.json`

## Important Implementation Notes

- Jupyter собирается из `docker/jupyter/Dockerfile`, а не берётся из `latest`
- Spark version зафиксирован на `3.5.0` и должен совпадать у Jupyter и Spark cluster
- `data/` примонтирована в Spark и Jupyter в оба пути:
  - `/home/jovyan/work/data`
  - `/home/jovyan/data`

Это сделано специально, чтобы и чтение, и запись из ноутбуков работали одинаково для driver и executors.

## Useful Commands

Проверить контейнеры:

```bash
docker compose ps
```

Логи Jupyter:

```bash
docker compose logs --tail=200 jupyter
```

Логи Spark:

```bash
docker compose logs --tail=200 spark-master spark-worker
```

Пересобрать только Jupyter:

```bash
docker compose build jupyter
docker compose up -d jupyter
```
