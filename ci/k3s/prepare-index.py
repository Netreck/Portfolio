import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from rag.app.core.paths import UPLOADS_DIR
from rag.app.core.settings import get_settings

settings = get_settings()
if not settings.openai_api_key or settings.openai_api_key.startswith("YOUR_"):
    raise SystemExit("Configure a valid OPENAI_API_KEY in the portfolio-rag Secret")

fingerprint = hashlib.sha256()
for value in (
    settings.embeddings_provider,
    settings.openai_embedding_model,
    str(settings.min_document_chars),
):
    fingerprint.update(value.encode() + b"\0")

for file in sorted(UPLOADS_DIR.iterdir()):
    if file.is_file() and file.name != ".gitkeep":
        fingerprint.update(file.name.encode() + b"\0")
        fingerprint.update(hashlib.sha256(file.read_bytes()).digest())

services = Path(__file__).parent / "rag" / "app" / "services"
for name in ("ingestion_service.py", "vector_store.py"):
    fingerprint.update((services / name).read_bytes())

storage = Path("/data")
index = storage / fingerprint.hexdigest()
active = Path("/runtime/vector_db")
active.unlink(missing_ok=True)

if not (index / ".ready").is_file():
    staging = Path(tempfile.mkdtemp(prefix=".index-", dir=storage))
    try:
        active.symlink_to(staging, target_is_directory=True)
        subprocess.run(
            [
                sys.executable,
                "-c",
                "from rag.app.services.ingestion_service import IngestionService; "
                "result = IngestionService().ingest_uploads_to_vector_db(reset_collection=False); "
                "assert result['chunks'] > 0, 'No documents indexed'; "
                "print(result)",
            ],
            check=True,
        )
        (staging / ".ready").touch()
        os.rename(staging, index)
    finally:
        active.unlink(missing_ok=True)
        if staging.exists():
            shutil.rmtree(staging)

active.symlink_to(index, target_is_directory=True)
print("Vector index ready", flush=True)
