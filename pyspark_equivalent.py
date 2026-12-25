# PySpark equivalent of the pandas pipeline - paste into a Fabric Notebook.
# In Fabric, `spark` is pre-provided and OneLake paths look like:
#   abfss://<workspace>@onelake.dfs.fabric.microsoft.com/<lakehouse>.Lakehouse/Tables/fact_sales
# Locally this file is documentation; it runs only if pyspark is installed.
try:
    from pyspark.sql import SparkSession, functions as F, Window
except ImportError:
    raise SystemExit("pyspark not installed locally - this is the Fabric Notebook version. "
                     "Run scripts/demo.py for the local pandas equivalent.")

spark = SparkSession.builder.appName("fabric-lakehouse-demo").getOrCreate()
bronze = spark.read.format("delta").load("onelake/bronze/sales")

silver = (bronze.dropDuplicates(["sale_id"])
          .filter(F.col("product_id").isNotNull() & (F.col("units") > 0))
          .withColumn("sale_date", F.to_date("sale_ts")))

# SCD2 current flag with a window function
w = Window.partitionBy("product_id").orderBy(F.col("effective_date").desc())
dim_product = (spark.read.format("delta").load("onelake/bronze/products")
               .withColumn("rn", F.row_number().over(w))
               .withColumn("is_current", F.col("rn") == 1).drop("rn"))

fact = (silver.join(dim_product, "product_id")
        .filter((F.col("sale_date") >= F.col("effective_date")))
        .withColumn("net_revenue",
                    F.round(F.col("units") * F.col("unit_price") * (1 - F.col("discount_pct")), 2)))
fact.write.format("delta").mode("overwrite").partitionBy("sale_date") \
    .save("onelake/gold/fact_sales")
# Fabric: OPTIMIZE fact_sales ZORDER BY (store_id, product_id); VACUUM fact_sales RETAIN 168 HOURS;
