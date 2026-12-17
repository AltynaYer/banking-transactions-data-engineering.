import os
import pytest
from banking.generate import batches, write_csv
pytest.importorskip("pyspark")
from banking.spark_pipeline import process, local_spark

@pytest.mark.delta
@pytest.mark.skipif(os.getenv("RUN_DELTA_TESTS") != "1", reason="Set RUN_DELTA_TESTS=1 to download/run Delta JVM dependencies")
def test_delta_end_to_end(tmp_path):
    # A fresh session separate from the non-Delta fixture.
    spark = local_spark(str(tmp_path / "warehouse"))
    try:
        first, second = batches(100)
        a, b = tmp_path / "a.csv", tmp_path / "b.csv"
        write_csv(a, first)
        write_csv(b, second)
        name = "banking_delta_test"
        process(spark, name, str(a), "a")
        result = process(spark, name, str(b), "b")
        assert result == process(spark, name, str(b), "b")
        assert result["silver_transactions"] == 100
        assert result["quarantined_events"] == 1
        assert spark.table(name + ".fact_transactions").count() == 100
    finally:
        spark.stop()
