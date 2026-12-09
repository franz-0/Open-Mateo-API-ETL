import io
import os
from pathlib import Path
from utils.logger import get_logger
from databricks.sdk import WorkspaceClient

logger = get_logger(__name__)

def upload_files_to_volume(file_paths: list[str], subfolder: str = "gold_layer_data") -> None:
    """Upload local Parquet files to a Databricks Unity Catalog Volume."""

    logger.info(f"Uploading {len(file_paths)} files to Databricks Volume under subfolder '{subfolder}'...")
    w = WorkspaceClient(
        host=os.getenv("HOST"),
        token=os.getenv("APIKEY"),
    )
    volume_path = os.getenv("VOLUME").rstrip("/")

    for path_str in file_paths:
        local_file = Path(path_str)
        dest = f"{volume_path}/{subfolder}/{local_file.name}"

        with open(local_file, "rb") as f:
            w.files.upload(dest, io.BytesIO(f.read()), overwrite=True)

        logger.info(f"Uploaded -> {dest}")