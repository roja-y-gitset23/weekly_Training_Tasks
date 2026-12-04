from .celery_app import celery
from .config import DOCS_DIR


@celery.task(name="ingest_documents")
def ingest_documents(path: str = DOCS_DIR):
    from .rag import ingest_directory
    return ingest_directory(path)