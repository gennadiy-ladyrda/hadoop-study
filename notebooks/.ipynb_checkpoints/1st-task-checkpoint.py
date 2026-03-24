from pyspark.sql import SparkSession

spark = SparkSession.builder \
    .master("spark://spark-master:7077") \
    .appName("test") \
    .getOrCreate()

spark.range(10).show()
