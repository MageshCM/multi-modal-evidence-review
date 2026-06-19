from src.pipeline import run_pipeline
from src.data_loader import DATASET_DIR, BASE_DIR
import os

if __name__ == "__main__":
    output_path = os.path.join(BASE_DIR, "dataset", "output.csv")

    run_pipeline(
        input_csv=os.path.join(DATASET_DIR, "claims.csv"),
        output_csv=output_path
    )