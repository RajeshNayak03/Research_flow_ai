"""Celery worker for RF_QUEUE=celery: `cd backend && celery -A app.worker worker --concurrency 2`."""
from . import db as dbm, jobs
from . import main  # noqa: F401  (registers the jobs and configures the engine and models)

dbm.init()
app = jobs.celery_app()


@app.task(name="researchflow.run")
def run(name: str, args: list) -> None:
    jobs.run(name, args)
