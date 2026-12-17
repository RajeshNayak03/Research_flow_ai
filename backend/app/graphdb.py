"""Optional Neo4j projection of each project's knowledge graph (workflow §14: "optional Neo4j stores
provenance-backed graph projections"). SQLite/PostgreSQL stays the source of truth: the projection is replaced
whole after every change, and nothing reads from Neo4j that the API serves. On when NEO4J_URL is set."""
import logging

from . import config, db as dbm
from .db import Document, GraphEntity, GraphRelation

log = logging.getLogger("researchflow.graphdb")
_driver = None


def _get():
    global _driver
    if _driver is None:
        from neo4j import GraphDatabase
        _driver = GraphDatabase.driver(config.NEO4J_URL, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))
    return _driver


def sync(pid: str) -> None:
    """Replace the project's projection: (:Entity)-[:REL {label, document_id, page, passage}]->(:Entity).
    Errors are logged, not raised: the projection is a copy and must not fail the request that changed the graph."""
    if not config.NEO4J_URL:
        return
    with dbm.SessionLocal() as s:
        ents = [{"id": e.id, "name": e.name, "type": e.type} for e in s.query(GraphEntity).filter_by(project_id=pid)]
        rels = [{"id": r.id, "source": r.source_id, "target": r.target_id, "label": r.label, "document_id": r.document_id,
                 "filename": (s.get(Document, r.document_id) or Document(filename="")).filename, "page": r.page,
                 "chunk_id": r.chunk_id} for r in s.query(GraphRelation).filter_by(project_id=pid)]
    try:
        with _get().session() as session:
            session.run("MATCH (e:Entity {project_id: $pid}) DETACH DELETE e", pid=pid)
            session.run("UNWIND $ents AS e CREATE (:Entity {project_id: $pid, id: e.id, name: e.name, type: e.type})",
                        pid=pid, ents=ents)
            session.run("UNWIND $rels AS r MATCH (a:Entity {project_id: $pid, id: r.source}), (b:Entity {project_id: $pid, id: r.target}) "
                        "CREATE (a)-[:REL {id: r.id, label: r.label, document_id: r.document_id, filename: r.filename, "
                        "page: r.page, chunk_id: r.chunk_id}]->(b)", pid=pid, rels=rels)
    except Exception as e:  # noqa: BLE001
        log.warning("Neo4j sync failed for project %s: %s", pid, e)
