"""Alembic environment: the models in app.db are the target; the URL comes from the app (DATABASE_URL)."""
from alembic import context

from app import config, db as dbm

url = context.config.attributes.get("url") or config.DATABASE_URL


def run() -> None:
    if context.is_offline_mode():
        context.configure(url=url, target_metadata=dbm.Base.metadata, literal_binds=True)
        with context.begin_transaction():
            context.run_migrations()
        return
    from sqlalchemy import create_engine

    def migrate(conn):
        context.configure(connection=conn, target_metadata=dbm.Base.metadata, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()

    if conn := context.config.attributes.get("connection"):  # the app passes its own (db.migrate)
        migrate(conn)
    else:
        with create_engine(url).connect() as c:
            migrate(c)
            c.commit()


run()
