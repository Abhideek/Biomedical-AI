"""
src/neo4j_client.py
====================
Neo4j 5.x client for the Drug Repurposing Knowledge Graph.

Every node stored has guaranteed attributes:
  id   (str) — canonical entity ID, e.g. "Compound::DRUGBANK::DB00945"
  name (str) — human-readable name,  e.g. "Aspirin"
  type (str) — entity type,           e.g. "Drug"

The frontend queries names directly via the id or name property.

Methods:
  connect()               — test and return the driver
  close()                 — close the driver
  create_indexes()        — create uniqueness/full-text indexes
  create_nodes(nodes)     — batch-upsert nodes
  create_relationships()  — batch-upsert edges
  run_query(cypher, params) — execute raw Cypher
  get_subgraph(entity_id, hops=2) — fetch subgraph for visualization
  get_path(entity1, entity2)      — shortest path between two entities
  get_drug_candidates(disease_id, limit=50) — candidate drugs for repurposing
  load_from_dataframes(nodes_df, edges_df) — bulk load from DataFrames

Usage:
    from src.neo4j_client import Neo4jClient
    client = Neo4jClient()
    client.connect()
    client.create_indexes()
    client.create_nodes(nodes_df)
    client.create_relationships(edges_df)
    subgraph = client.get_subgraph("Disease::MESH::D000544", hops=2)
"""

from __future__ import annotations

import sys
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional, Tuple

import pandas as pd
from loguru import logger

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import settings

# ══════════════════════════════════════════════════════════════════════════
# DATA CLASSES
# ══════════════════════════════════════════════════════════════════════════


@dataclass
class Neo4jNode:
    """Represents a node to be upserted into Neo4j."""

    id: str              # canonical entity ID
    name: str            # human-readable name
    type: str            # Drug | Disease | Gene | Tissue | Pathway | SideEffect
    extra: Dict[str, Any] = field(default_factory=dict)

    def as_properties(self) -> Dict[str, Any]:
        props = {"id": self.id, "name": self.name, "type": self.type}
        props.update(self.extra)
        return props


@dataclass
class Neo4jRelationship:
    """Represents a relationship to be upserted into Neo4j."""

    source_id: str
    target_id: str
    relation: str        # e.g. TREATS, BINDS, INHIBITS
    score: float = 1.0
    source_db: str = ""
    year: Optional[int] = None
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SubgraphResult:
    """Result of a get_subgraph() call — ready for 3D graph rendering."""

    nodes: List[Dict[str, Any]]         # [{id, name, type, degree}, ...]
    edges: List[Dict[str, Any]]         # [{source, target, relation, score}, ...]
    center_id: str
    hops: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "nodes": self.nodes,
            "edges": self.edges,
            "center_id": self.center_id,
            "hops": self.hops,
            "node_count": len(self.nodes),
            "edge_count": len(self.edges),
        }


# ══════════════════════════════════════════════════════════════════════════
# NEO4J CLIENT
# ══════════════════════════════════════════════════════════════════════════

# Neo4j 5.x node label → entity type mapping
LABEL_TYPE_MAP = {
    "Drug": "Drug",
    "Disease": "Disease",
    "Gene": "Gene",
    "Tissue": "Tissue",
    "Pathway": "Pathway",
    "SideEffect": "SideEffect",
}

# Relation → Cypher relationship type (must be valid Neo4j identifiers)
RELATION_CYPHER_MAP = {
    "treats": "TREATS",
    "palliates": "PALLIATES",
    "binds": "BINDS",
    "inhibits": "INHIBITS",
    "activates": "ACTIVATES",
    "upregulates": "UPREGULATES",
    "downregulates": "DOWNREGULATES",
    "associated_with": "ASSOCIATED_WITH",
    "interacts_with": "INTERACTS_WITH",
    "contraindicated_with": "CONTRAINDICATED_WITH",
    "metabolized_by": "METABOLIZED_BY",
    "carried_by": "CARRIED_BY",
    "transported_by": "TRANSPORTED_BY",
    "has_side_effect": "HAS_SIDE_EFFECT",
    "expressed_in": "EXPRESSED_IN",
    "in_clinical_trial_for": "IN_CLINICAL_TRIAL_FOR",
    "has_pubmed_evidence": "HAS_PUBMED_EVIDENCE",
    "related_to": "RELATED_TO",
}


def _to_cypher_rel(relation: str) -> str:
    """Convert a relation string to a valid Neo4j relationship type."""
    return RELATION_CYPHER_MAP.get(
        relation.lower(), relation.upper().replace("-", "_").replace(" ", "_")
    )


class Neo4jClient:
    """
    Neo4j 5.x Python driver client for the Drug Repurposing Knowledge Graph.

    Thread-safe: driver is created once, sessions are short-lived.
    Supports both sync and async usage patterns via sync_driver.
    """

    BATCH_SIZE = 1000   # nodes/edges per transaction batch

    def __init__(
        self,
        uri: Optional[str] = None,
        user: Optional[str] = None,
        password: Optional[str] = None,
        database: Optional[str] = None,
    ):
        self.uri = uri or settings.neo4j_uri
        self.user = user or settings.neo4j_user
        self.password = password or settings.neo4j_password
        self.database = database or settings.neo4j_database
        self._driver = None

    # ──────────────────────────────────────────────────────────────────
    # Connection management

    def connect(self) -> Any:
        """
        Open and verify the Neo4j connection.
        Returns the driver instance.
        Raises ConnectionError if Neo4j is unreachable.
        """
        try:
            from neo4j import GraphDatabase
            self._driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password),
                max_connection_pool_size=settings.neo4j_max_connection_pool_size,
                connection_timeout=settings.neo4j_connection_timeout,
            )
            # Verify connectivity
            self._driver.verify_connectivity()
            logger.success(f"[Neo4j] Connected: {self.uri} (database={self.database})")
            return self._driver
        except ImportError:
            raise RuntimeError(
                "neo4j package not installed. Run: pip install neo4j"
            )
        except Exception as e:
            raise ConnectionError(
                f"[Neo4j] Cannot connect to {self.uri}: {e}. "
                f"Is Neo4j running? Try: docker compose up -d neo4j"
            ) from e

    def close(self) -> None:
        """Close the driver and all connections."""
        if self._driver:
            self._driver.close()
            self._driver = None
            logger.info("[Neo4j] Driver closed.")

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *args):
        self.close()

    @contextmanager
    def _session(self) -> Generator:
        """Context manager for a database session."""
        if self._driver is None:
            self.connect()
        session = self._driver.session(database=self.database)
        try:
            yield session
        finally:
            session.close()

    def is_connected(self) -> bool:
        """Check if the driver is live."""
        if self._driver is None:
            return False
        try:
            self._driver.verify_connectivity()
            return True
        except Exception:
            return False

    # ──────────────────────────────────────────────────────────────────
    # Schema setup

    def create_indexes(self) -> None:
        """
        Create uniqueness constraints and full-text indexes for all node labels.
        Idempotent — safe to call multiple times.
        """
        constraints = [
            ("Drug",        "id"),
            ("Disease",     "id"),
            ("Gene",        "id"),
            ("Tissue",      "id"),
            ("Pathway",     "id"),
            ("SideEffect",  "id"),
        ]

        name_indexes = [
            ("Drug",        "name"),
            ("Disease",     "name"),
            ("Gene",        "name"),
        ]

        with self._session() as session:
            # Uniqueness constraints on id
            for label, prop in constraints:
                cypher = (
                    f"CREATE CONSTRAINT IF NOT EXISTS "
                    f"FOR (n:{label}) REQUIRE n.{prop} IS UNIQUE"
                )
                try:
                    session.run(cypher)
                    logger.debug(f"[Neo4j] Constraint created: {label}.{prop}")
                except Exception as e:
                    logger.warning(f"[Neo4j] Constraint {label}.{prop}: {e}")

            # Range index on name for fast lookup
            for label, prop in name_indexes:
                cypher = (
                    f"CREATE INDEX {label.lower()}_{prop}_idx IF NOT EXISTS "
                    f"FOR (n:{label}) ON (n.{prop})"
                )
                try:
                    session.run(cypher)
                    logger.debug(f"[Neo4j] Index created: {label}.{prop}")
                except Exception as e:
                    logger.warning(f"[Neo4j] Index {label}.{prop}: {e}")

            # Full-text search index for entity name lookup
            try:
                session.run(
                    "CREATE FULLTEXT INDEX entity_name_fulltext IF NOT EXISTS "
                    "FOR (n:Drug|Disease|Gene|Tissue|Pathway|SideEffect) ON EACH [n.name, n.id]"
                )
                logger.debug("[Neo4j] Full-text index created on name+id")
            except Exception as e:
                logger.warning(f"[Neo4j] Full-text index: {e}")

        logger.success("[Neo4j] Indexes and constraints applied.")

    def drop_all_data(self) -> None:
        """
        ⚠️  DELETE ALL NODES AND RELATIONSHIPS.
        Use only for fresh loads during development.
        """
        logger.warning("[Neo4j] Dropping all data …")
        with self._session() as session:
            session.run("MATCH (n) DETACH DELETE n")
        logger.warning("[Neo4j] All data dropped.")

    # ──────────────────────────────────────────────────────────────────
    # Write operations

    def create_nodes(self, nodes: List[Neo4jNode]) -> int:
        """
        Batch-upsert nodes using MERGE on `id`.
        Every node is guaranteed to have: id, name, type.

        Returns total nodes created/updated.
        """
        total = 0
        for batch_start in range(0, len(nodes), self.BATCH_SIZE):
            batch = nodes[batch_start: batch_start + self.BATCH_SIZE]
            batch_data = [
                {
                    "id": n.id,
                    "name": n.name or n.id,  # fallback name = id
                    "type": n.type,
                    **n.extra,
                }
                for n in batch
            ]

            # Group by type to use correct label
            by_type: Dict[str, List[Dict]] = {}
            for row in batch_data:
                t = row.get("type", "Unknown")
                by_type.setdefault(t, []).append(row)

            with self._session() as session:
                for label, type_batch in by_type.items():
                    safe_label = label.replace(" ", "_").replace("-", "_")
                    cypher = (
                        f"UNWIND $rows AS row "
                        f"MERGE (n:{safe_label} {{id: row.id}}) "
                        f"SET n.name = row.name, n.type = row.type, n += row"
                    )
                    try:
                        result = session.run(cypher, rows=type_batch)
                        total += len(type_batch)
                    except Exception as e:
                        logger.error(f"[Neo4j] create_nodes({label}): {e}")

        logger.success(f"[Neo4j] Upserted {total:,} nodes")
        return total

    def create_relationships(self, relationships: List[Neo4jRelationship]) -> int:
        """
        Batch-upsert relationships.
        Looks up source and target nodes by `id`.

        Returns total relationships created/updated.
        """
        total = 0

        # Group by relation type (so we can build dynamic Cypher)
        by_relation: Dict[str, List[Neo4jRelationship]] = {}
        for rel in relationships:
            by_relation.setdefault(rel.relation, []).append(rel)

        for relation, rels in by_relation.items():
            cypher_rel = _to_cypher_rel(relation)
            cypher = (
                "UNWIND $rows AS row "
                "MATCH (src {id: row.source_id}) "
                "MATCH (tgt {id: row.target_id}) "
                f"MERGE (src)-[r:{cypher_rel}]->(tgt) "
                "SET r.score = row.score, "
                "    r.source_db = row.source_db, "
                "    r.year = row.year, "
                "    r.relation = row.relation"
            )

            batch_data = [
                {
                    "source_id": r.source_id,
                    "target_id": r.target_id,
                    "relation": r.relation,
                    "score": r.score,
                    "source_db": r.source_db,
                    "year": r.year,
                }
                for r in rels
            ]

            with self._session() as session:
                for batch_start in range(0, len(batch_data), self.BATCH_SIZE):
                    chunk = batch_data[batch_start: batch_start + self.BATCH_SIZE]
                    try:
                        session.run(cypher, rows=chunk)
                        total += len(chunk)
                    except Exception as e:
                        logger.error(
                            f"[Neo4j] create_relationships({relation}): {e}"
                        )

        logger.success(f"[Neo4j] Upserted {total:,} relationships")
        return total

    # ──────────────────────────────────────────────────────────────────
    # Query operations

    def run_query(
        self,
        cypher: str,
        params: Optional[Dict[str, Any]] = None,
        timeout: int = 30,
    ) -> List[Dict[str, Any]]:
        """
        Execute a raw Cypher query and return results as list of dicts.

        Args:
            cypher: Cypher query string
            params: Query parameters
            timeout: Query timeout in seconds

        Returns: List of result record dicts
        """
        with self._session() as session:
            try:
                result = session.run(cypher, parameters=params or {}, timeout=timeout)
                return [dict(record) for record in result]
            except Exception as e:
                logger.error(f"[Neo4j] Query error: {e}\nCypher: {cypher[:200]}")
                raise

    def get_node_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a single node by its canonical id."""
        results = self.run_query(
            "MATCH (n {id: $id}) RETURN n.id AS id, n.name AS name, n.type AS type",
            {"id": entity_id},
        )
        return results[0] if results else None

    def get_node_by_name(self, name: str, entity_type: str = "") -> Optional[Dict[str, Any]]:
        """Fetch a node by its name (case-insensitive)."""
        if entity_type:
            cypher = (
                "MATCH (n) WHERE toLower(n.name) = toLower($name) AND n.type = $type "
                "RETURN n.id AS id, n.name AS name, n.type AS type LIMIT 1"
            )
            results = self.run_query(cypher, {"name": name, "type": entity_type})
        else:
            cypher = (
                "MATCH (n) WHERE toLower(n.name) = toLower($name) "
                "RETURN n.id AS id, n.name AS name, n.type AS type LIMIT 1"
            )
            results = self.run_query(cypher, {"name": name})
        return results[0] if results else None

    def search_entities(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Full-text search across all entity names.
        Falls back to CONTAINS search if full-text index is unavailable.
        """
        try:
            cypher = (
                "CALL db.index.fulltext.queryNodes('entity_name_fulltext', $query) "
                "YIELD node, score "
                "RETURN node.id AS id, node.name AS name, node.type AS type, score "
                f"ORDER BY score DESC LIMIT {limit}"
            )
            return self.run_query(cypher, {"query": f"{query}~"})
        except Exception:
            # Fallback: simple CONTAINS
            cypher = (
                "MATCH (n) WHERE toLower(n.name) CONTAINS toLower($query) "
                "RETURN n.id AS id, n.name AS name, n.type AS type "
                f"LIMIT {limit}"
            )
            return self.run_query(cypher, {"query": query})

    def get_subgraph(
        self,
        entity_id: str,
        hops: int = 2,
        max_nodes: int = 150,
        max_edges: int = 400,
    ) -> SubgraphResult:
        """
        Fetch a subgraph centered on entity_id within `hops` hops.
        Returns SubgraphResult ready for 3D graph rendering.

        Args:
            entity_id:  Canonical entity ID (e.g. "Disease::MESH::D000544")
            hops:       Number of relationship hops to traverse (1–3)
            max_nodes:  Maximum nodes to return
            max_edges:  Maximum edges to return
        """
        # Neo4j APOC variable-length path query
        cypher = f"""
            MATCH path = (center {{id: $entity_id}})-[*1..{hops}]-(neighbor)
            WITH center, collect(DISTINCT neighbor)[..{max_nodes - 1}] AS neighbors,
                 collect(DISTINCT relationships(path)) AS all_rels
            UNWIND neighbors AS n
            RETURN
                center.id AS center_id, center.name AS center_name, center.type AS center_type,
                n.id AS node_id, n.name AS node_name, n.type AS node_type
            LIMIT {max_nodes}
        """
        node_rows = self.run_query(cypher, {"entity_id": entity_id})

        # Collect unique node IDs
        node_ids: set = {entity_id}
        nodes_out: List[Dict] = []
        if node_rows:
            # Add center
            nodes_out.append({
                "id": node_rows[0]["center_id"],
                "name": node_rows[0]["center_name"],
                "type": node_rows[0]["center_type"],
                "is_center": True,
            })
            for row in node_rows:
                nid = row["node_id"]
                if nid and nid not in node_ids:
                    node_ids.add(nid)
                    nodes_out.append({
                        "id": nid,
                        "name": row["node_name"] or nid,
                        "type": row["node_type"] or "Unknown",
                        "is_center": False,
                    })

        # Fetch edges between collected nodes
        node_id_list = list(node_ids)
        edge_cypher = """
            MATCH (src)-[r]->(tgt)
            WHERE src.id IN $ids AND tgt.id IN $ids
            RETURN src.id AS source, tgt.id AS target,
                   type(r) AS relation,
                   r.score AS score, r.source_db AS source_db
            LIMIT $max_edges
        """
        edge_rows = self.run_query(
            edge_cypher, {"ids": node_id_list, "max_edges": max_edges}
        )
        edges_out = [
            {
                "source": row["source"],
                "target": row["target"],
                "relation": row["relation"],
                "score": row.get("score") or 1.0,
                "source_db": row.get("source_db") or "",
            }
            for row in edge_rows
        ]

        # Add degree info to nodes
        degree_map: Dict[str, int] = {}
        for edge in edges_out:
            degree_map[edge["source"]] = degree_map.get(edge["source"], 0) + 1
            degree_map[edge["target"]] = degree_map.get(edge["target"], 0) + 1
        for node in nodes_out:
            node["degree"] = degree_map.get(node["id"], 0)

        return SubgraphResult(
            nodes=nodes_out,
            edges=edges_out,
            center_id=entity_id,
            hops=hops,
        )

    def get_path(
        self,
        entity1: str,
        entity2: str,
        max_hops: int = 4,
    ) -> List[Dict[str, Any]]:
        """
        Find the shortest path between two entities.
        Returns list of nodes and edges in path order.
        """
        cypher = f"""
            MATCH path = shortestPath(
                (a {{id: $id1}})-[*1..{max_hops}]-(b {{id: $id2}})
            )
            RETURN
                [n IN nodes(path) | {{id: n.id, name: n.name, type: n.type}}] AS path_nodes,
                [r IN relationships(path) | {{
                    relation: type(r),
                    score: r.score,
                    source: startNode(r).id,
                    target: endNode(r).id
                }}] AS path_edges,
                length(path) AS path_length
        """
        results = self.run_query(cypher, {"id1": entity1, "id2": entity2})
        if not results:
            return []
        return [{
            "nodes": results[0]["path_nodes"],
            "edges": results[0]["path_edges"],
            "length": results[0]["path_length"],
        }]

    def get_drug_candidates(
        self,
        disease_id: str,
        limit: int = 50,
        exclude_relation: str = "TREATS",
    ) -> List[Dict[str, Any]]:
        """
        Query Neo4j for candidate drugs for a disease.

        Strategy:
          1. Find drugs that bind/inhibit/activate genes associated with the disease
          2. Exclude drugs already known to treat this disease
          3. Score by shared gene count

        Returns list of {drug_id, drug_name, shared_genes, score}
        """
        cypher = f"""
            MATCH (disease {{id: $disease_id}})
            MATCH (disease)--(gene:Gene)
            MATCH (drug:Drug)-[r]-(gene)
            WHERE type(r) IN ['BINDS', 'INHIBITS', 'ACTIVATES', 'INTERACTS_WITH']
            AND NOT (drug)-[:{exclude_relation}]->(disease)
            WITH drug, COUNT(DISTINCT gene) AS shared_genes,
                 AVG(r.score) AS avg_score
            ORDER BY shared_genes DESC, avg_score DESC
            RETURN
                drug.id AS drug_id,
                drug.name AS drug_name,
                shared_genes,
                avg_score
            LIMIT $limit
        """
        rows = self.run_query(cypher, {"disease_id": disease_id, "limit": limit})
        return [
            {
                "drug_id": r["drug_id"],
                "drug_name": r["drug_name"] or r["drug_id"],
                "shared_genes": r["shared_genes"],
                "score": float(r.get("avg_score") or 0.5),
            }
            for r in rows
        ]

    def get_known_associations(self, disease_id: str) -> List[str]:
        """
        Return list of drug IDs already known to treat a disease.
        Used to filter out known pairs from repurposing predictions.
        """
        cypher = """
            MATCH (drug:Drug)-[:TREATS|:PALLIATES]->(disease {id: $disease_id})
            RETURN drug.id AS drug_id
        """
        rows = self.run_query(cypher, {"disease_id": disease_id})
        return [r["drug_id"] for r in rows if r.get("drug_id")]

    def get_graph_stats(self) -> Dict[str, Any]:
        """Return high-level graph statistics."""
        stats: Dict[str, Any] = {}

        stats["total_nodes"] = self.run_query("MATCH (n) RETURN count(n) AS c")[0]["c"]
        stats["total_edges"] = self.run_query("MATCH ()-[r]->() RETURN count(r) AS c")[0]["c"]

        for label in ["Drug", "Disease", "Gene", "Tissue", "Pathway", "SideEffect"]:
            result = self.run_query(
                f"MATCH (n:{label}) RETURN count(n) AS c"
            )
            stats[f"count_{label.lower()}"] = result[0]["c"] if result else 0

        rel_counts = self.run_query(
            "MATCH ()-[r]->() RETURN type(r) AS rel, count(r) AS c ORDER BY c DESC LIMIT 20"
        )
        stats["relation_types"] = {r["rel"]: r["c"] for r in rel_counts}

        return stats

    # ──────────────────────────────────────────────────────────────────
    # Bulk load helpers

    def load_from_dataframes(
        self,
        nodes_df: pd.DataFrame,
        edges_df: pd.DataFrame,
    ) -> Tuple[int, int]:
        """
        Bulk-load nodes and relationships from DataFrames.

        nodes_df columns: id, name, type
        edges_df columns: head, relation, tail [, score, source_db, year]

        Returns (nodes_loaded, edges_loaded)
        """
        # Validate nodes_df
        required_node_cols = {"id", "name", "type"}
        missing = required_node_cols - set(nodes_df.columns)
        if missing:
            raise ValueError(f"nodes_df missing columns: {missing}")

        # Build Neo4jNode objects
        nodes = [
            Neo4jNode(
                id=str(row["id"]),
                name=str(row["name"]),
                type=str(row["type"]),
            )
            for _, row in nodes_df.iterrows()
            if str(row.get("id", "")).strip()
        ]

        # Build Neo4jRelationship objects
        rels = [
            Neo4jRelationship(
                source_id=str(row["head"]),
                target_id=str(row["tail"]),
                relation=str(row.get("relation", "related_to")),
                score=float(row.get("score", 1.0) or 1.0),
                source_db=str(row.get("source_db", "")),
                year=int(row["year"]) if row.get("year") and str(row["year"]).isdigit() else None,
            )
            for _, row in edges_df.iterrows()
            if str(row.get("head", "")).strip() and str(row.get("tail", "")).strip()
        ]

        n_loaded = self.create_nodes(nodes)
        e_loaded = self.create_relationships(rels)
        return n_loaded, e_loaded

    def sync_from_triples(
        self,
        triples_path: Optional[Path] = None,
        nodes_path: Optional[Path] = None,
    ) -> Tuple[int, int]:
        """Load nodes and edges TSV files from processed_data_dir into Neo4j."""
        processed_dir = Path(settings.processed_data_dir)
        e_path = Path(triples_path) if triples_path else (processed_dir / "edges.tsv")
        n_path = Path(nodes_path) if nodes_path else (processed_dir / "nodes.tsv")
        if not e_path.exists():
            logger.warning(f"[Neo4j] Triples file not found at {e_path}; skipping sync.")
            return 0, 0
        edges_df = pd.read_csv(e_path, sep="\t", dtype=str).fillna("")
        if n_path.exists():
            nodes_df = pd.read_csv(n_path, sep="\t", dtype=str).fillna("")
        else:
            node_rows = []
            seen = set()
            for _, row in edges_df.iterrows():
                for col, name_col in [("head", "head_name"), ("tail", "tail_name")]:
                    nid = str(row.get(col, "")).strip()
                    if nid and nid not in seen:
                        seen.add(nid)
                        ntype = nid.split("::")[0] if "::" in nid else "Unknown"
                        if ntype == "Compound":
                            ntype = "Drug"
                        node_rows.append({"id": nid, "name": row.get(name_col, nid) or nid, "type": ntype})
            nodes_df = pd.DataFrame(node_rows, columns=["id", "name", "type"])
        return self.load_from_dataframes(nodes_df, edges_df)

    def health_check(self) -> Dict[str, Any]:
        """Return Neo4j health information."""
        try:
            result = self.run_query(
                "CALL dbms.components() YIELD name, versions, edition "
                "RETURN name, versions[0] AS version, edition"
            )
            return {
                "status": "healthy",
                "uri": self.uri,
                "version": result[0].get("version", "unknown") if result else "unknown",
                "edition": result[0].get("edition", "unknown") if result else "unknown",
            }
        except Exception as e:
            return {"status": "unhealthy", "error": str(e), "uri": self.uri}

    def __repr__(self) -> str:
        connected = "connected" if self.is_connected() else "disconnected"
        return f"Neo4jClient(uri={self.uri}, status={connected})"
