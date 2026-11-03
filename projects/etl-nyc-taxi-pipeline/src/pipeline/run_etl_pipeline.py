import logging
import time
import os

#choose the extractor based on config
from src.extract.extract_bq import extract_data as extract_bq
from src.extract.extract_url import extract_data as extract_url

from src.transform.transform_pipeline import transform_data 
from src.utils.pipeline_utils import run_stage
from src.load.write_parquet import write_parquet
from src.load.load_to_bigquery import load_to_bigquery

def _get_extractor(config: dict):
    """Return the extract function matching config['source']['type']."""
    source_type = config["source"].get("type", "public")  # default: no-account
    if source_type == "bigquery":
        return extract_bq
    return extract_url

def run_pipeline(resolved_configs):
    
    pipeline_start = time.time()
    
    logging.info(
        f"Pipeline started | source_type={resolved_configs['source'].get('type', 'public')} "
        f"| start_date={resolved_configs['source']['start_date']} "
        f"| end_date={resolved_configs['source']['end_date']}"
    )

    raw_data = run_stage(
        "Extract",
        _get_extractor(resolved_configs),
        resolved_configs
    )
    
    logging.info("Data extraction completed.")
    
    clean_data = run_stage(
        "Transform",
        transform_data,
        raw_data,
        resolved_configs
    )
    
    logging.info("Data transformation completed.")
    
    file_name = resolved_configs["filename"]["mart"].format(
        start_date=resolved_configs["source"]["start_date"],
        end_date=resolved_configs["source"]["end_date"]
    )
    output_path = os.path.join(resolved_configs["output"]["output_path"], file_name)
    
    run_stage(
        "Load - Parquet",
        write_parquet,
        clean_data,
        output_path
    )
    
    logging.info(f"Data loading completed. Parquet file written to {output_path}")
    
    # Load to BigQuery only on the bigquery source path.
    # The public/no-account path stops at the Parquet write, which is what
    # feeds the DuckDB + Metabase layers, so nothing downstream is lost.
    if resolved_configs["source"].get("type", "public") == "bigquery":
        run_stage(
            "Load - Bigquery",
            load_to_bigquery,
            clean_data,
            resolved_configs
        )
        logging.info(
            f"Data loaded into BigQuery table "
            f"{resolved_configs['gcp']['dataset_id']}.{resolved_configs['gcp']['table_id']}"
        )
    else:
        logging.info("Skipping BigQuery load (public/no-account mode).")
    
    pipeline_end = time.time()
    
    logging.info(
        f"Pipeline completed successfully | Total runtime: {pipeline_end - pipeline_start:.2f} seconds"
    )
    
    return clean_data