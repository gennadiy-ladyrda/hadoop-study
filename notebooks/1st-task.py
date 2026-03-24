import os
from pathlib import Path

from pyspark.sql import SparkSession, functions as F


SPARK_MASTER = os.getenv("SPARK_MASTER", "spark://spark-master:7077")


def find_transactions_path() -> str:
    candidates = [
        Path("/home/jovyan/data/transactions.json"),
        Path("/home/jovyan/work/data/transactions.json"),
        Path("../data/transactions.json"),
        Path("data/transactions.json"),
    ]

    for candidate in candidates:
        if candidate.exists():
            return str(candidate)

    raise FileNotFoundError("transactions.json not found in data/ or mounted Jupyter paths")


if "spark" not in globals():
    spark = (
        SparkSession.builder
        .master(SPARK_MASTER)
        .appName("transactions-notebook")
        .getOrCreate()
    )

transactions_path = find_transactions_path()
df = spark.read.json(transactions_path)

print(f"Loaded data from: {transactions_path}")
df.show()

summary = (
    df.groupBy("country")
    .agg(
        F.sum("amount").alias("total_amount"),
        F.count("*").alias("tx_count"),
    )
    .orderBy("country")
)

summary.show()
