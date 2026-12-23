"""Dataproc Serverless PySpark preprocessing & feature engineering batch job."""

from __future__ import annotations

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="Serverless PySpark housing feature preprocessing.")
    parser.add_argument(
        "--input-uri",
        default="gs://YOUR_PROJECT_ID-mlops-demo/data/housing-price-predictor/sample_housing.csv",
    )
    parser.add_argument(
        "--output-uri",
        default="gs://YOUR_PROJECT_ID-mlops-demo/spark/preprocessed_housing",
    )
    args = parser.parse_args()

    from pyspark.sql import SparkSession
    from pyspark.sql import functions as F

    spark = (
        SparkSession.builder.appName("housing-pyspark-prep-v1")
        .getOrCreate()
    )

    df = spark.read.option("header", "true").option("inferSchema", "true").csv(args.input_uri)

    # Filter positive SalePrice & GrLivArea and engineer domain interaction features
    cleaned = (
        df.filter((F.col("SalePrice") > 0) & (F.col("GrLivArea") > 0))
        .withColumn(
            "liv_area_to_lot_ratio",
            F.round(F.col("GrLivArea") / F.greatest(F.col("LotArea"), F.lit(1.0)), 4),
        )
        .withColumn(
            "structure_age_years",
            F.greatest(F.lit(2026) - F.col("YearBuilt"), F.lit(0)),
        )
        .withColumn(
            "quality_area_index",
            F.round(F.col("OverallQual") * F.col("GrLivArea"), 1),
        )
    )

    row_count = cleaned.count()
    print(f"Processed {row_count} rows via Dataproc Serverless PySpark; writing to {args.output_uri}")
    cleaned.write.mode("overwrite").parquet(args.output_uri)
    spark.stop()


if __name__ == "__main__":
    main()
