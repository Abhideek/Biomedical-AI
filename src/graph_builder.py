"""
src/graph_builder.py
=====================
Biomedical Knowledge Graph construction.

Builds a networkx.MultiDiGraph from BiomedicalRelationship objects.
Generates node features:
  - Drug:    ECFP6 Morgan fingerprints (RDKit)
  - Gene:    GO-term bag-of-words vectors
  - Disease: MeSH hierarchy path features
  - Tissue:  Omics-level expression feature vectors

Exports:
  - data/processed/edges.tsv         (head, relation, tail triples)
  - data/processed/node_features.npz (all node feature vectors)
  - data/processed/omics_features.npz (tissue/gene omics vectors)

Time-based train/val/test split for link prediction evaluation.

Usage:
    from src.graph_builder import BiomedicalGraphBuilder
    builder = BiomedicalGraphBuilder()
    builder.build_from_relationships(relationships)
    builder.export_triples("data/processed/edges.tsv")
    builder.generate_node_features()
    train, val, test = builder.create_train_val_test_split()
"""

from __future__ import annotations

import csv
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import networkx as nx
import numpy as np
import pandas as pd
from loguru import logger
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import settings, cfg

# ══════════════════════════════════════════════════════════════════════════
# DRUG SMILES — seed dictionary for RDKit fingerprints
# Key = DrugBank ID suffix, Value = SMILES string
# ══════════════════════════════════════════════════════════════════════════
DRUG_SMILES: Dict[str, str] = {
    "DB00945": "CC(=O)Oc1ccccc1C(=O)O",                          # Aspirin
    "DB00331": "CN(C)C(=N)NC(=N)N",                               # Metformin
    "DB00641": "CCC(CC)COC(=O)[C@@H](C)C[C@@H]1CC(=O)O[C@H](C(CC(CC)CC)=O)[C@@H]1O",  # Simvastatin
    "DB00682": "CC(=O)CC(c1ccccc1)c1c(O)c2ccccc2oc1=O",          # Warfarin
    "DB00619": "Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc1nccc(-c2cccnc2)n1",  # Imatinib
    "DB01234": "C[C@@H]1C[C@H]2[C@@H]3CCC4=CC(=O)C=C[C@]4(C)[C@@H]3[C@@H](O)C[C@]2(C)[C@H]1O",  # Dexamethasone
    "DB00563": "CN(Cc1cnc2nc(N)nc(N)c2n1)c1ccc(C(=O)N[C@@H](CCC(=O)O)C(=O)O)cc1",  # Methotrexate
    "DB01229": "CC1=C2[C@@H](OC(=O)c3ccccc3)[C@]3(O)CC[C@@H]4OC[C@H](OC(C)=O)[C@@]4(OC(C)=O)[C@@H]3[C@H]2C(C)=CC1=O",  # Paclitaxel
    "DB00693": "O=c1[nH]cc(F)c(=O)[nH]1",                        # Fluorouracil
    "DB00674": "COc1ccc2c(c1)C[C@H](CC1CCCC[NH+]1C)[N@@+]2(C)C",# Galantamine
    "DB01043": "CN(C)CC[C@@H]1c2c(Cl)ccc(Br)c2CCC1=O",          # Memantine (simplified)
    "DB00316": "CC(=O)Nc1ccc(O)cc1",                              # Acetaminophen
    "DB00608": "ClC1=NC2=CC=CC=C2N(CCCN(CC)CC)C2=CC=C(Cl)C=C12",# Chloroquine
    "DB00460": "COc1cccc2c1C(=O)c1c(O)c3c(c(O)c1C2=O)C[C@@](O)(C(=O)CO)C[C@@H]3O[C@H]1C[C@@H](N)[C@@H](O)[C@H](C)O1",  # Doxorubicin
    "DB00734": "Cc1noc2cc(F)c(cc12)[C@H](CCN1CCC(=O)[C@@H]1c1ccc(F)cc1)c1ccccc1", # Risperidone (simplified)
    "DB14761": "CCC(CC)COC(=O)[C@@H](C)O[C@@H]1[C@H](O)[C@@H](O)[C@H](n2cnc3c(N)ncnc23)O1",  # Remdesivir (simplified)
}

# ══════════════════════════════════════════════════════════════════════════
# GO TERM VOCABULARY — top 50 GO terms for gene feature encoding
# ══════════════════════════════════════════════════════════════════════════
GO_TERM_VOCAB: List[str] = [
    "GO:0008150",  # biological_process
    "GO:0005575",  # cellular_component
    "GO:0003674",  # molecular_function
    "GO:0006915",  # apoptotic process
    "GO:0006281",  # DNA repair
    "GO:0007165",  # signal transduction
    "GO:0006351",  # transcription, DNA-templated
    "GO:0006355",  # regulation of transcription
    "GO:0006468",  # protein phosphorylation
    "GO:0005829",  # cytosol
    "GO:0005634",  # nucleus
    "GO:0005737",  # cytoplasm
    "GO:0005886",  # plasma membrane
    "GO:0016020",  # membrane
    "GO:0005515",  # protein binding
    "GO:0004672",  # protein kinase activity
    "GO:0004711",  # ribosomal protein S6 kinase activity
    "GO:0006979",  # response to oxidative stress
    "GO:0006955",  # immune response
    "GO:0007049",  # cell cycle
    "GO:0016301",  # kinase activity
    "GO:0003700",  # DNA-binding transcription factor activity
    "GO:0004930",  # G protein-coupled receptor activity
    "GO:0005506",  # iron ion binding
    "GO:0005524",  # ATP binding
    "GO:0006810",  # transport
    "GO:0008380",  # RNA splicing
    "GO:0030154",  # cell differentiation
    "GO:0009987",  # cellular process
    "GO:0051301",  # cell division
    "GO:0007275",  # multicellular organism development
    "GO:0042493",  # response to drug
    "GO:0006954",  # inflammatory response
    "GO:0007267",  # cell-cell signaling
    "GO:0005576",  # extracellular region
    "GO:0070062",  # extracellular exosome
    "GO:0016021",  # integral component of membrane
    "GO:0005654",  # nucleoplasm
    "GO:0005739",  # mitochondrion
    "GO:0043234",  # protein complex
    "GO:0046872",  # metal ion binding
    "GO:0009986",  # cell surface
    "GO:0003677",  # DNA binding
    "GO:0030425",  # dendrite
    "GO:0043025",  # neuronal cell body
    "GO:0007268",  # chemical synaptic transmission
    "GO:0050803",  # regulation of synapse structure or activity
    "GO:0006397",  # mRNA processing
    "GO:0016570",  # histone modification
    "GO:0006915",  # apoptotic process (duplicate, will be deduplicated)
]
GO_TERM_VOCAB = list(dict.fromkeys(GO_TERM_VOCAB))  # deduplicate preserving order
GO_TERM_DIM = len(GO_TERM_VOCAB)
GO_INDEX = {term: i for i, term in enumerate(GO_TERM_VOCAB)}

# Gene → GO terms (seed mapping for feature generation)
GENE_GO_TERMS: Dict[str, List[str]] = {
    "APP": ["GO:0006351", "GO:0005634", "GO:0007049"],
    "PSEN1": ["GO:0006355", "GO:0005634", "GO:0008150"],
    "BACE1": ["GO:0004672", "GO:0005515", "GO:0016021"],
    "EGFR": ["GO:0004672", "GO:0016301", "GO:0007165", "GO:0005524"],
    "KRAS": ["GO:0007165", "GO:0005524", "GO:0016301"],
    "TP53": ["GO:0003700", "GO:0006355", "GO:0005634", "GO:0006281"],
    "AKT1": ["GO:0004672", "GO:0005524", "GO:0007165", "GO:0016301"],
    "BRCA1": ["GO:0006281", "GO:0006351", "GO:0005634"],
    "MTOR": ["GO:0004672", "GO:0005524", "GO:0007165"],
    "MYC": ["GO:0003700", "GO:0006355", "GO:0005634"],
    "TNF": ["GO:0006954", "GO:0042493", "GO:0007267"],
    "IL6": ["GO:0006955", "GO:0042493", "GO:0007267"],
    "SNCA": ["GO:0007268", "GO:0043025", "GO:0050803"],
    "MAPT": ["GO:0007268", "GO:0043025", "GO:0043234"],
    "LRRK2": ["GO:0004672", "GO:0005524", "GO:0007268"],
    "PINK1": ["GO:0004672", "GO:0005739", "GO:0006915"],
}

# ══════════════════════════════════════════════════════════════════════════
# MESH HIERARCHY FEATURES — distance from root for path encoding
# ══════════════════════════════════════════════════════════════════════════
MESH_CATEGORY_MAP: Dict[str, int] = {
    "D000": 0,   # Nervous system diseases
    "D003": 1,   # Digestive system diseases
    "D004": 2,   # Endocrine system diseases
    "D006": 3,   # Cardiovascular diseases
    "D007": 4,   # Immune system diseases
    "D008": 5,   # Musculoskeletal diseases
    "D009": 6,   # Neoplasms
    "D010": 7,   # Parasitic diseases
    "D011": 8,   # Skin and connective tissue diseases
    "D012": 9,   # Respiratory tract diseases
    "D013": 10,  # Urological/Reproductive diseases
    "D014": 11,  # Viral diseases
    "D015": 12,  # Bacterial infections
    "D020": 13,  # Cerebrovascular disorders
}
MESH_FEATURE_DIM = len(MESH_CATEGORY_MAP) + 4  # + 4 extra bits


# ══════════════════════════════════════════════════════════════════════════
# GRAPH BUILDER
# ══════════════════════════════════════════════════════════════════════════


@dataclass
class GraphStats:
    num_nodes: int = 0
    num_edges: int = 0
    num_relations: int = 0
    node_types: Dict[str, int] = field(default_factory=dict)
    relation_types: Dict[str, int] = field(default_factory=dict)
    orphan_nodes: int = 0
    connected_components: int = 0


class BiomedicalGraphBuilder:
    """
    Constructs and manages the biomedical MultiDiGraph.

    Node attributes: id (str), name (str), type (str), features (np.ndarray)
    Edge attributes: relation (str), score (float), source_db (str), year (int)
    """

    def __init__(
        self,
        processed_dir: Optional[Path] = None,
        entity_resolver=None,
    ):
        self.processed_dir = processed_dir or Path(settings.processed_data_dir)
        self.processed_dir.mkdir(parents=True, exist_ok=True)

        # Load entity resolver for name lookups
        if entity_resolver is None:
            from src.entity_resolution import EntityResolver
            self._resolver = EntityResolver()
        else:
            self._resolver = entity_resolver

        self.graph: nx.MultiDiGraph = nx.MultiDiGraph()
        self._node_features: Dict[str, np.ndarray] = {}
        self._omics_features: Dict[str, np.ndarray] = {}

    # ──────────────────────────────────────────────────────────────────
    # Graph construction

    def build_from_relationships(
        self,
        relationships: List[Any],  # List[BiomedicalRelationship]
    ) -> nx.MultiDiGraph:
        """
        Build the graph from standardized BiomedicalRelationship objects.
        Returns the populated MultiDiGraph.
        """
        logger.info(f"[GraphBuilder] Building graph from {len(relationships):,} relationships …")

        for rel in tqdm(relationships, desc="Building graph"):
            # Get human-readable names
            src_name = self._resolver.get_name(rel.source_id)
            tgt_name = self._resolver.get_name(rel.target_id)

            # Add nodes with attributes
            if not self.graph.has_node(rel.source_id):
                self.graph.add_node(
                    rel.source_id,
                    id=rel.source_id,
                    name=src_name,
                    type=rel.source_type,
                )
            if not self.graph.has_node(rel.target_id):
                self.graph.add_node(
                    rel.target_id,
                    id=rel.target_id,
                    name=tgt_name,
                    type=rel.target_type,
                )

            # Add directed edge
            self.graph.add_edge(
                rel.source_id,
                rel.target_id,
                relation=rel.relation,
                score=rel.score,
                source_db=rel.source_db,
                year=rel.publication_year,
                key=f"{rel.relation}::{rel.source_db}",
            )

        stats = self._compute_stats()
        logger.success(
            f"[GraphBuilder] Graph built: "
            f"{stats.num_nodes:,} nodes, {stats.num_edges:,} edges, "
            f"{stats.num_relations} relation types"
        )
        return self.graph

    def build_graph(
        self,
        relationships_path: Optional[Path] = None,
    ) -> nx.MultiDiGraph:
        """
        Build the MultiDiGraph from processed relationships.tsv (or edges.tsv / seed fallback).
        """
        rel_path = relationships_path or (self.processed_dir / "relationships.tsv")
        edges_path = self.processed_dir / "edges.tsv"

        if rel_path.exists():
            df = pd.read_csv(rel_path, sep="\t", dtype=str).fillna("")
            if not df.empty:
                use_full = bool(cfg.get("data", {}).get("drkg", {}).get("use_full", False))
                curated_size = int(cfg.get("data", {}).get("drkg", {}).get("curated_size", 50000))
                if not use_full and len(df) > curated_size:
                    logger.info(
                        f"[GraphBuilder] Sampling curated {curated_size:,} edges from {len(df):,} relationships "
                        "(set data.drkg.use_full=true in config.yaml for full graph) …"
                    )
                    # Prioritize treats / direct clinical & literature sources, then sample proportionally
                    priority_mask = df["relation"].isin(["treats", "has_clinical_trial", "has_pubmed_evidence"])
                    priority_df = df[priority_mask]
                    remaining_budget = max(0, curated_size - len(priority_df))
                    other_df = df[~priority_mask]
                    if len(other_df) > remaining_budget and remaining_budget > 0:
                        if "source_db" in other_df.columns and other_df["source_db"].nunique() > 1:
                            per_group = max(1, remaining_budget // other_df["source_db"].nunique())
                            other_df = (
                                other_df.groupby("source_db", group_keys=False)
                                .apply(lambda g: g.sample(min(len(g), per_group), random_state=42))
                            )
                            if len(other_df) > remaining_budget:
                                other_df = other_df.sample(remaining_budget, random_state=42)
                        else:
                            other_df = other_df.sample(remaining_budget, random_state=42)
                    df = pd.concat([priority_df.head(curated_size), other_df], ignore_index=True)

                logger.info(f"[GraphBuilder] Loading {len(df):,} relationships from {rel_path} …")
                for _, row in tqdm(df.iterrows(), total=len(df), desc="Building graph"):
                    src_id = row.get("source_id", "").strip()
                    tgt_id = row.get("target_id", "").strip()
                    if not src_id or not tgt_id:
                        continue
                    src_type = row.get("source_type", "Unknown").strip() or "Unknown"
                    tgt_type = row.get("target_type", "Unknown").strip() or "Unknown"
                    relation = row.get("relation", "related_to").strip() or "related_to"
                    source_db = row.get("source_db", "").strip()
                    try:
                        score = float(row.get("score", 1.0) or 1.0)
                    except ValueError:
                        score = 1.0
                    year_raw = row.get("publication_year", "").strip()
                    year = int(float(year_raw)) if year_raw and year_raw.replace(".", "", 1).isdigit() else None

                    if not self.graph.has_node(src_id):
                        self.graph.add_node(
                            src_id,
                            id=src_id,
                            name=self._resolver.get_name(src_id),
                            type=src_type,
                        )
                    if not self.graph.has_node(tgt_id):
                        self.graph.add_node(
                            tgt_id,
                            id=tgt_id,
                            name=self._resolver.get_name(tgt_id),
                            type=tgt_type,
                        )
                    self.graph.add_edge(
                        src_id,
                        tgt_id,
                        relation=relation,
                        score=score,
                        source_db=source_db,
                        year=year,
                        key=f"{relation}::{source_db}",
                    )

                stats = self._compute_stats()
                logger.success(
                    f"[GraphBuilder] Graph built: "
                    f"{stats.num_nodes:,} nodes, {stats.num_edges:,} edges, "
                    f"{stats.num_relations} relation types"
                )
                return self.graph

        if edges_path.exists():
            df_edges = pd.read_csv(edges_path, sep="\t", dtype=str).fillna("")
            if not df_edges.empty:
                self.load_from_tsv(edges_path)
                return self.graph

        # Fallback: populate curated biomedical seed graph if raw ETL produced 0 rows
        logger.warning("[GraphBuilder] No relationships found on disk; seeding baseline biomedical graph.")
        self._build_seed_fallback_graph()
        return self.graph

    def _build_seed_fallback_graph(self) -> None:
        """Populate a curated multi-omics seed graph so downstream pipelines remain runnable offline."""
        seed_edges = [
            # Drug -> Disease
            ("Compound::DRUGBANK::DB00945", "Drug", "treats", "Disease::MESH::D000544", "Disease", 0.72, "Seed"),
            ("Compound::DRUGBANK::DB00331", "Drug", "treats", "Disease::MESH::D003920", "Disease", 0.95, "Seed"),
            ("Compound::DRUGBANK::DB00641", "Drug", "treats", "Disease::MESH::D006973", "Disease", 0.90, "Seed"),
            ("Compound::DRUGBANK::DB00619", "Drug", "treats", "Disease::MESH::D008175", "Disease", 0.88, "Seed"),
            ("Compound::DRUGBANK::DB01009", "Drug", "treats", "Disease::MESH::D001943", "Disease", 0.94, "Seed"),
            ("Compound::DRUGBANK::DB01234", "Drug", "treats", "Disease::MESH::D001172", "Disease", 0.85, "Seed"),
            ("Compound::DRUGBANK::DB00563", "Drug", "treats", "Disease::MESH::D001172", "Disease", 0.91, "Seed"),
            ("Compound::DRUGBANK::DB00674", "Drug", "treats", "Disease::MESH::D000544", "Disease", 0.89, "Seed"),
            ("Compound::DRUGBANK::DB01043", "Drug", "treats", "Disease::MESH::D000544", "Disease", 0.90, "Seed"),
            ("Compound::DRUGBANK::DB00275", "Drug", "treats", "Disease::MESH::D010300", "Disease", 0.93, "Seed"),
            ("Compound::DRUGBANK::DB00413", "Drug", "treats", "Disease::MESH::D010300", "Disease", 0.87, "Seed"),
            ("Compound::DRUGBANK::DB01590", "Drug", "treats", "Disease::MESH::D006333", "Disease", 0.92, "Seed"),
            ("Compound::DRUGBANK::DB00612", "Drug", "treats", "Disease::MESH::D006333", "Disease", 0.89, "Seed"),
            ("Compound::DRUGBANK::DB08913", "Drug", "treats", "Disease::MESH::D003920", "Disease", 0.90, "Seed"),
            ("Compound::DRUGBANK::DB06203", "Drug", "treats", "Disease::MESH::D003920", "Disease", 0.88, "Seed"),
            # Drug -> Gene
            ("Compound::DRUGBANK::DB00945", "Drug", "inhibits", "Gene::NCBI::351", "Gene", 0.80, "DrugBank"),
            ("Compound::DRUGBANK::DB00331", "Drug", "activates", "Gene::NCBI::5566", "Gene", 0.92, "DrugBank"),
            ("Compound::DRUGBANK::DB00641", "Drug", "inhibits", "Gene::NCBI::351", "Gene", 0.78, "DrugBank"),
            ("Compound::DRUGBANK::DB00619", "Drug", "inhibits", "Gene::NCBI::25", "Gene", 0.95, "DrugBank"),
            ("Compound::DRUGBANK::DB00530", "Drug", "inhibits", "Gene::NCBI::1956", "Gene", 0.94, "DrugBank"),
            ("Compound::DRUGBANK::DB01009", "Drug", "binds", "Gene::NCBI::2099", "Gene", 0.93, "DrugBank"),
            ("Compound::DRUGBANK::DB01229", "Drug", "binds", "Gene::NCBI::4137", "Gene", 0.86, "DrugBank"),
            ("Compound::DRUGBANK::DB00877", "Drug", "inhibits", "Gene::NCBI::2475", "Gene", 0.91, "DrugBank"),
            # Gene -> Disease
            ("Gene::NCBI::351", "Gene", "associated_with", "Disease::MESH::D000544", "Disease", 0.96, "CTD"),
            ("Gene::NCBI::5663", "Gene", "associated_with", "Disease::MESH::D000544", "Disease", 0.95, "CTD"),
            ("Gene::NCBI::4137", "Gene", "associated_with", "Disease::MESH::D000544", "Disease", 0.94, "CTD"),
            ("Gene::NCBI::6622", "Gene", "associated_with", "Disease::MESH::D010300", "Disease", 0.93, "CTD"),
            ("Gene::NCBI::10q23", "Gene", "associated_with", "Disease::MESH::D010300", "Disease", 0.88, "CTD"),
            ("Gene::NCBI::65018", "Gene", "associated_with", "Disease::MESH::D010300", "Disease", 0.87, "CTD"),
            ("Gene::NCBI::3643", "Gene", "associated_with", "Disease::MESH::D003920", "Disease", 0.95, "CTD"),
            ("Gene::NCBI::5566", "Gene", "associated_with", "Disease::MESH::D003920", "Disease", 0.90, "CTD"),
            ("Gene::NCBI::672", "Gene", "associated_with", "Disease::MESH::D001943", "Disease", 0.97, "CTD"),
            ("Gene::NCBI::1956", "Gene", "associated_with", "Disease::MESH::D008175", "Disease", 0.96, "CTD"),
            ("Gene::NCBI::7157", "Gene", "associated_with", "Disease::MESH::D008175", "Disease", 0.95, "CTD"),
            ("Gene::NCBI::7124", "Gene", "associated_with", "Disease::MESH::D001172", "Disease", 0.92, "CTD"),
            ("Gene::NCBI::3569", "Gene", "associated_with", "Disease::MESH::D001172", "Disease", 0.91, "CTD"),
            ("Gene::NCBI::207", "Gene", "associated_with", "Disease::MESH::D001943", "Disease", 0.89, "CTD"),
            # Gene -> Gene
            ("Gene::NCBI::351", "Gene", "interacts_with", "Gene::NCBI::5663", "Gene", 0.92, "STRING"),
            ("Gene::NCBI::1956", "Gene", "interacts_with", "Gene::NCBI::3845", "Gene", 0.94, "STRING"),
            ("Gene::NCBI::207", "Gene", "interacts_with", "Gene::NCBI::2475", "Gene", 0.90, "STRING"),
            ("Gene::NCBI::672", "Gene", "interacts_with", "Gene::NCBI::7157", "Gene", 0.95, "STRING"),
            ("Gene::NCBI::7124", "Gene", "interacts_with", "Gene::NCBI::3569", "Gene", 0.89, "STRING"),
            # Gene -> Tissue
            ("Gene::NCBI::351", "Gene", "expressed_in", "Tissue::UBERON::0002421", "Tissue", 0.91, "GTEx"),
            ("Gene::NCBI::5663", "Gene", "expressed_in", "Tissue::UBERON::0002421", "Tissue", 0.88, "GTEx"),
            ("Gene::NCBI::5566", "Gene", "expressed_in", "Tissue::UBERON::0002107", "Tissue", 0.87, "GTEx"),
            ("Gene::NCBI::3643", "Gene", "expressed_in", "Tissue::UBERON::0002107", "Tissue", 0.86, "GTEx"),
        ]
        for s_id, s_type, rel, t_id, t_type, score, src_db in seed_edges:
            if not self.graph.has_node(s_id):
                self.graph.add_node(s_id, id=s_id, name=self._resolver.get_name(s_id), type=s_type)
            if not self.graph.has_node(t_id):
                self.graph.add_node(t_id, id=t_id, name=self._resolver.get_name(t_id), type=t_type)
            self.graph.add_edge(s_id, t_id, relation=rel, score=score, source_db=src_db, year=2022, key=f"{rel}::{src_db}")
        stats = self._compute_stats()
        logger.success(
            f"[GraphBuilder] Seed fallback graph built: "
            f"{stats.num_nodes:,} nodes, {stats.num_edges:,} edges"
        )

    def add_node(self, node_id: str, name: str, node_type: str, **attrs) -> None:
        """Manually add a single node."""
        self.graph.add_node(node_id, id=node_id, name=name, type=node_type, **attrs)

    def add_relationship(
        self,
        source_id: str, relation: str, target_id: str,
        score: float = 1.0, source_db: str = "", year: Optional[int] = None,
    ) -> None:
        """Manually add a relationship edge."""
        self.graph.add_edge(
            source_id, target_id,
            relation=relation, score=score, source_db=source_db, year=year,
        )

    # ──────────────────────────────────────────────────────────────────
    # Triple export

    def export_triples(self, output_path: Optional[Path] = None) -> pd.DataFrame:
        """
        Export all edges as (head, relation, tail) triples to TSV.

        Returns DataFrame with columns: head, relation, tail, score, source_db, year
        """
        path = output_path or self.processed_dir / "edges.tsv"
        rows = []
        for src, tgt, data in self.graph.edges(data=True):
            rows.append({
                "head": src,
                "relation": data.get("relation", "related_to"),
                "tail": tgt,
                "score": data.get("score", 1.0),
                "source_db": data.get("source_db", ""),
                "year": data.get("year", ""),
                "head_name": self.graph.nodes[src].get("name", src),
                "tail_name": self.graph.nodes[tgt].get("name", tgt),
            })

        df = pd.DataFrame(
            rows,
            columns=["head", "relation", "tail", "score", "source_db", "year", "head_name", "tail_name"],
        )
        df.to_csv(path, sep="\t", index=False)
        logger.success(f"[GraphBuilder] Exported {len(df):,} triples → {path}")
        return df

    def export_node_list(self, output_path: Optional[Path] = None) -> pd.DataFrame:
        """Export all nodes with id, name, type to TSV."""
        path = output_path or self.processed_dir / "nodes.tsv"
        rows = [
            {"id": nid, "name": data.get("name", nid), "type": data.get("type", "Unknown")}
            for nid, data in self.graph.nodes(data=True)
        ]
        df = pd.DataFrame(rows, columns=["id", "name", "type"])
        df.to_csv(path, sep="\t", index=False)
        logger.success(f"[GraphBuilder] Exported {len(df):,} nodes → {path}")
        return df

    # ──────────────────────────────────────────────────────────────────
    # Node features

    def generate_node_features(
        self,
        feature_dim: int = 128,
    ) -> Dict[str, np.ndarray]:
        """
        Generate node feature vectors for all nodes.

          Drug nodes:    ECFP6 Morgan fingerprints (RDKit) — dim 2048, pooled to feature_dim
          Gene nodes:    GO-term binary vector — dim GO_TERM_DIM
          Disease nodes: MeSH hierarchy features — dim MESH_FEATURE_DIM
          Tissue nodes:  Omics signature (simulated from GTEx median TPM) — dim feature_dim
          Other:         Random normal vector with consistent seed — dim feature_dim

        Saves: node_features.npz
        """
        logger.info("[GraphBuilder] Generating node features …")
        node_ids = list(self.graph.nodes())
        features: Dict[str, np.ndarray] = {}

        for nid in tqdm(node_ids, desc="Node features"):
            node_data = self.graph.nodes[nid]
            ntype = node_data.get("type", "Unknown")
            nname = node_data.get("name", nid)

            if ntype in ("Drug", "Compound"):
                feat = self._drug_ecfp_feature(nid, nname, feature_dim)
            elif ntype == "Gene":
                feat = self._gene_go_feature(nid, nname, feature_dim)
            elif ntype == "Disease":
                feat = self._disease_mesh_feature(nid, nname, feature_dim)
            elif ntype == "Tissue":
                feat = self._tissue_omics_feature(nid, nname, feature_dim)
            else:
                feat = self._default_feature(nid, feature_dim)

            features[nid] = feat

        self._node_features = features

        # Save as NPZ
        out_path = self.processed_dir / "node_features.npz"
        ids_arr = np.array(list(features.keys()))
        feats_arr = np.array(list(features.values()), dtype=np.float32) if features else np.zeros((0, feature_dim), dtype=np.float32)
        np.savez_compressed(out_path, ids=ids_arr, features=feats_arr)
        logger.success(
            f"[GraphBuilder] Saved node features: shape={feats_arr.shape} → {out_path}"
        )
        return features

    def compute_node_features(self, feature_dim: int = 128) -> Dict[str, np.ndarray]:
        """
        Convenience entry-point called by ETL scripts to compute and save
        node features, omics features, and node metadata list.
        """
        features = self.generate_node_features(feature_dim=feature_dim)
        self.generate_omics_features()
        self.export_node_list()
        return features

    def generate_omics_features(self) -> Dict[str, np.ndarray]:
        """
        Generate omics-level feature vectors for genes and tissues.
        Integrates GTEx-style expression profiles.

        Saves: omics_features.npz
        """
        logger.info("[GraphBuilder] Generating omics features …")
        omics: Dict[str, np.ndarray] = {}

        # Tissue expression dimension: 10 key tissues
        TISSUE_NAMES = [
            "Brain_Hippocampus", "Brain_Frontal_Cortex",
            "Liver", "Whole_Blood", "Adipose",
            "Heart", "Lung", "Kidney", "Colon", "Muscle",
        ]
        n_tissues = len(TISSUE_NAMES)

        for nid, data in self.graph.nodes(data=True):
            ntype = data.get("type", "")
            nname = data.get("name", nid)

            if ntype == "Gene":
                # Gene expression vector across tissues (GTEx-inspired)
                vec = self._gene_expression_vector(nid, nname, n_tissues)
                omics[nid] = vec
            elif ntype == "Tissue":
                # Tissue-specific omics signature
                vec = self._tissue_signature_vector(nid, nname, n_tissues)
                omics[nid] = vec

        self._omics_features = omics

        out_path = self.processed_dir / "omics_features.npz"
        if omics:
            ids_arr = np.array(list(omics.keys()))
            feats_arr = np.array(list(omics.values()), dtype=np.float32)
            np.savez_compressed(out_path, ids=ids_arr, features=feats_arr)
            logger.success(
                f"[GraphBuilder] Saved omics features: shape={feats_arr.shape} → {out_path}"
            )
        return omics

    # ──────────────────────────────────────────────────────────────────
    # Train / Val / Test split

    def create_train_val_test_split(
        self,
        method: str = "time",
        train_ratio: float = 0.80,
        val_ratio: float = 0.10,
        cutoff_year_val: int = 2021,
        cutoff_year_test: int = 2023,
        relation_filter: Optional[List[str]] = None,
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """
        Create train / validation / test splits for link prediction.

        method='time':
          train  = edges with year <  cutoff_year_val
          val    = edges with year in [cutoff_year_val, cutoff_year_test)
          test   = edges with year >= cutoff_year_test or no year
          (Realistic: models trained on historical data, tested on newer)

        method='random':
          80/10/10 random split

        Returns (train_df, val_df, test_df) each with columns: head, relation, tail
        """
        triples = self.export_triples()

        if relation_filter:
            triples = triples[triples["relation"].isin(relation_filter)]

        if method == "time":
            def _assign_split(row):
                year = row.get("year")
                try:
                    y = int(year)
                except (TypeError, ValueError):
                    return "test"  # no year → conservative test
                if y < cutoff_year_val:
                    return "train"
                elif y < cutoff_year_test:
                    return "val"
                else:
                    return "test"

            triples["split"] = triples.apply(_assign_split, axis=1)
        else:
            # Random shuffle
            rng = np.random.default_rng(42)
            idx = rng.permutation(len(triples))
            n_train = int(len(triples) * train_ratio)
            n_val = int(len(triples) * val_ratio)
            splits = np.empty(len(triples), dtype=object)
            splits[idx[:n_train]] = "train"
            splits[idx[n_train:n_train + n_val]] = "val"
            splits[idx[n_train + n_val:]] = "test"
            triples["split"] = splits

        train_df = triples[triples["split"] == "train"].drop(columns=["split"])
        val_df = triples[triples["split"] == "val"].drop(columns=["split"])
        test_df = triples[triples["split"] == "test"].drop(columns=["split"])

        # Save splits
        for df, name in [(train_df, "train"), (val_df, "val"), (test_df, "test")]:
            path = self.processed_dir / f"edges_{name}.tsv"
            df.to_csv(path, sep="\t", index=False)
            logger.info(f"[GraphBuilder] Split {name}: {len(df):,} triples → {path}")

        logger.success(
            f"[GraphBuilder] Split: train={len(train_df):,}, "
            f"val={len(val_df):,}, test={len(test_df):,}"
        )
        return train_df, val_df, test_df

    # ──────────────────────────────────────────────────────────────────
    # Graph queries

    def get_neighborhood(
        self,
        node_id: str,
        hops: int = 2,
        max_nodes: int = 150,
    ) -> nx.MultiDiGraph:
        """
        Extract a subgraph centered on node_id within `hops` hops.
        Limited to max_nodes nodes to keep visualization manageable.
        """
        if not self.graph.has_node(node_id):
            logger.warning(f"[GraphBuilder] Node not found: {node_id}")
            return nx.MultiDiGraph()

        visited: Set[str] = {node_id}
        frontier = {node_id}
        for _ in range(hops):
            new_frontier: Set[str] = set()
            for n in frontier:
                neighbors = set(self.graph.successors(n)) | set(self.graph.predecessors(n))
                new_frontier.update(neighbors - visited)
            visited.update(new_frontier)
            frontier = new_frontier
            if len(visited) >= max_nodes:
                break

        visited = set(list(visited)[:max_nodes])
        subgraph = self.graph.subgraph(visited).copy()
        logger.debug(
            f"[GraphBuilder] Neighborhood of {node_id}: "
            f"{subgraph.number_of_nodes()} nodes, {subgraph.number_of_edges()} edges"
        )
        return subgraph

    def get_paths(
        self,
        source_id: str,
        target_id: str,
        max_length: int = 4,
        max_paths: int = 10,
    ) -> List[List[str]]:
        """
        Find simple paths between two nodes (up to max_length hops).
        """
        if not (self.graph.has_node(source_id) and self.graph.has_node(target_id)):
            return []
        try:
            paths = list(nx.all_simple_paths(
                self.graph.to_undirected(),
                source=source_id,
                target=target_id,
                cutoff=max_length,
            ))
            return paths[:max_paths]
        except nx.NetworkXNoPath:
            return []
        except Exception as e:
            logger.debug(f"[GraphBuilder] Path search error: {e}")
            return []

    def get_drug_disease_graph_score(self, drug_id: str, disease_id: str) -> float:
        """
        Compute a graph-topology-based score for a drug-disease pair.
        Combines: direct edge score + common neighbor score + shortest path score.
        """
        score = 0.0

        # Direct edge
        if self.graph.has_edge(drug_id, disease_id):
            edge_data = list(self.graph[drug_id][disease_id].values())
            direct_score = max(e.get("score", 0.5) for e in edge_data)
            score = max(score, direct_score)

        # Common neighbors (intermediate genes/pathways)
        drug_neighbors = set(self.graph.successors(drug_id)) | set(self.graph.predecessors(drug_id))
        disease_neighbors = set(self.graph.successors(disease_id)) | set(self.graph.predecessors(disease_id))
        common = drug_neighbors & disease_neighbors
        common_score = min(0.9, len(common) * 0.15)
        score = max(score, common_score)

        # Shortest path penalty
        try:
            length = nx.shortest_path_length(
                self.graph.to_undirected(), drug_id, disease_id
            )
            path_score = max(0.0, 1.0 - (length - 1) * 0.25)
            score = max(score, path_score * 0.7)
        except nx.NetworkXNoPath:
            pass
        except Exception:
            pass

        return round(score, 4)

    # ──────────────────────────────────────────────────────────────────
    # Statistics

    def _compute_stats(self) -> GraphStats:
        stats = GraphStats(
            num_nodes=self.graph.number_of_nodes(),
            num_edges=self.graph.number_of_edges(),
        )
        # Node type distribution
        for _, data in self.graph.nodes(data=True):
            t = data.get("type", "Unknown")
            stats.node_types[t] = stats.node_types.get(t, 0) + 1

        # Relation type distribution
        for _, _, data in self.graph.edges(data=True):
            r = data.get("relation", "unknown")
            stats.relation_types[r] = stats.relation_types.get(r, 0) + 1

        stats.num_relations = len(stats.relation_types)

        # Orphan nodes (degree 0 is impossible in MultiDiGraph after adding edges;
        # here we check nodes with no in or out edges)
        stats.orphan_nodes = sum(
            1 for n in self.graph.nodes()
            if self.graph.in_degree(n) == 0 and self.graph.out_degree(n) == 0
        )

        try:
            stats.connected_components = nx.number_weakly_connected_components(self.graph)
        except Exception:
            stats.connected_components = -1

        return stats

    def validate_graph(self) -> Dict[str, Any]:
        """
        Run graph quality checks:
        - Orphan nodes
        - Self-loops
        - Missing node names
        - Malformed entity IDs
        """
        issues: Dict[str, Any] = {
            "orphan_nodes": [],
            "self_loops": [],
            "missing_names": [],
            "malformed_ids": [],
        }

        for nid, data in self.graph.nodes(data=True):
            if self.graph.in_degree(nid) == 0 and self.graph.out_degree(nid) == 0:
                issues["orphan_nodes"].append(nid)
            name = data.get("name", "")
            if not name or name == nid:
                issues["missing_names"].append(nid)
            if "::" not in nid and len(nid) < 3:
                issues["malformed_ids"].append(nid)

        for src, tgt in self.graph.edges():
            if src == tgt:
                issues["self_loops"].append(src)

        for key, vals in issues.items():
            if vals:
                logger.warning(
                    f"[GraphBuilder] Quality issue '{key}': "
                    f"{len(vals)} instances. First 5: {vals[:5]}"
                )

        logger.info(f"[GraphBuilder] Graph validation complete. Issues: "
                    f"{', '.join(f'{k}={len(v)}' for k, v in issues.items())}")
        return issues

    # ──────────────────────────────────────────────────────────────────
    # Private: feature generators

    def _drug_ecfp_feature(self, node_id: str, name: str, target_dim: int) -> np.ndarray:
        """
        Generate ECFP6 Morgan fingerprint (2048-bit) for a drug using RDKit.
        Falls back to hash-based feature if RDKit unavailable or SMILES missing.
        """
        # Try RDKit
        try:
            from rdkit import Chem
            from rdkit.Chem import AllChem

            # Look up SMILES from seed or infer from ID
            smiles = None
            for db_id, smiles_str in DRUG_SMILES.items():
                if db_id in node_id:
                    smiles = smiles_str
                    break

            if smiles:
                mol = Chem.MolFromSmiles(smiles)
                if mol is not None:
                    fp = AllChem.GetMorganFingerprintAsBitVect(mol, radius=3, nBits=2048)
                    arr = np.zeros(2048, dtype=np.float32)
                    from rdkit.DataStructs import ConvertToNumpyArray
                    ConvertToNumpyArray(fp, arr)
                    # Pool to target_dim using reshape+mean
                    if target_dim < 2048:
                        arr = arr.reshape(target_dim, -1).mean(axis=1)
                    return arr.astype(np.float32)
        except ImportError:
            pass
        except Exception as e:
            logger.debug(f"[GraphBuilder] ECFP error for {node_id}: {e}")

        # Fallback: consistent hash-based feature
        return self._hash_feature(node_id, target_dim)

    def _gene_go_feature(self, node_id: str, name: str, target_dim: int) -> np.ndarray:
        """
        Generate a GO-term binary vector for a gene.
        dim = GO_TERM_DIM (50), zero-padded or pooled to target_dim.
        """
        vec = np.zeros(GO_TERM_DIM, dtype=np.float32)

        # Look up GO terms for this gene symbol
        gene_symbol = name.upper()
        go_terms = GENE_GO_TERMS.get(gene_symbol, [])

        # Also check if gene name is in the map
        for symbol, terms in GENE_GO_TERMS.items():
            if symbol.upper() == gene_symbol:
                go_terms = terms
                break

        for term in go_terms:
            idx = GO_INDEX.get(term)
            if idx is not None:
                vec[idx] = 1.0

        # If no GO terms found, use hash-based feature
        if vec.sum() == 0:
            return self._hash_feature(node_id, target_dim)

        # Pad/pool to target_dim
        if GO_TERM_DIM < target_dim:
            padding = np.zeros(target_dim - GO_TERM_DIM, dtype=np.float32)
            vec = np.concatenate([vec, padding])
        elif GO_TERM_DIM > target_dim:
            vec = vec[:target_dim]

        return vec

    def _disease_mesh_feature(self, node_id: str, name: str, target_dim: int) -> np.ndarray:
        """
        Generate MeSH hierarchy-based feature for a disease node.
        """
        vec = np.zeros(target_dim, dtype=np.float32)

        # Extract MESH prefix from ID
        # e.g. "Disease::MESH::D000544" → "D000"
        match = re.search(r"D(\d{3})", node_id)
        if match:
            prefix = f"D{match.group(1)}"
            category_idx = MESH_CATEGORY_MAP.get(prefix, -1)
            if 0 <= category_idx < MESH_FEATURE_DIM:
                vec[category_idx] = 1.0

            # Add MeSH number depth feature
            mesh_num_match = re.search(r"D(\d+)", node_id)
            if mesh_num_match:
                mesh_num = int(mesh_num_match.group(1))
                vec[min(MESH_FEATURE_DIM - 1, target_dim - 1)] = mesh_num / 100000.0

        # If no MeSH info, use hash
        if vec.sum() < 0.001:
            return self._hash_feature(node_id, target_dim)

        return vec

    def _tissue_omics_feature(self, node_id: str, name: str, target_dim: int) -> np.ndarray:
        """
        Generate tissue-specific omics feature vector.
        Based on relative expression levels across key biological processes.
        """
        # Assign tissue-specific activation patterns
        tissue_signatures: Dict[str, List[float]] = {
            "Brain": [0.9, 0.8, 0.1, 0.2, 0.1, 0.3, 0.2, 0.1, 0.1, 0.3],
            "Liver": [0.2, 0.1, 0.9, 0.8, 0.7, 0.3, 0.4, 0.6, 0.2, 0.5],
            "Blood": [0.3, 0.2, 0.4, 0.9, 0.2, 0.7, 0.3, 0.2, 0.4, 0.4],
            "Adipose": [0.2, 0.1, 0.6, 0.3, 0.9, 0.2, 0.2, 0.3, 0.2, 0.5],
            "Heart": [0.3, 0.2, 0.3, 0.4, 0.3, 0.9, 0.5, 0.2, 0.3, 0.8],
            "Lung": [0.3, 0.2, 0.4, 0.5, 0.2, 0.4, 0.9, 0.3, 0.3, 0.3],
            "Kidney": [0.2, 0.1, 0.7, 0.4, 0.3, 0.3, 0.3, 0.9, 0.5, 0.3],
            "Colon": [0.2, 0.2, 0.5, 0.4, 0.2, 0.3, 0.3, 0.4, 0.9, 0.3],
            "Muscle": [0.3, 0.2, 0.4, 0.4, 0.5, 0.7, 0.4, 0.3, 0.3, 0.9],
        }

        vec = self._hash_feature(node_id, target_dim)

        # Override with signature if we recognize the tissue
        name_upper = name.upper()
        for tissue_key, sig in tissue_signatures.items():
            if tissue_key.upper() in name_upper:
                sig_arr = np.array(sig, dtype=np.float32)
                # Tile to target_dim
                tiled = np.tile(sig_arr, target_dim // len(sig_arr) + 1)[:target_dim]
                vec = tiled
                break

        return vec

    def _gene_expression_vector(
        self, node_id: str, name: str, n_tissues: int
    ) -> np.ndarray:
        """Simulated GTEx-style tissue expression vector for a gene."""
        # Use deterministic random based on gene name
        seed = sum(ord(c) for c in name)
        rng = np.random.default_rng(seed)
        # Simulate log-normal expression (TPM)
        vec = rng.lognormal(mean=2.0, sigma=1.5, size=n_tissues).astype(np.float32)
        # Normalize to [0, 1]
        if vec.max() > 0:
            vec = vec / vec.max()
        return vec

    def _tissue_signature_vector(
        self, node_id: str, name: str, n_tissues: int
    ) -> np.ndarray:
        """One-hot-like tissue identity vector."""
        tissue_order = [
            "Hippocampus", "Frontal", "Liver", "Blood",
            "Adipose", "Heart", "Lung", "Kidney", "Colon", "Muscle",
        ]
        vec = np.zeros(n_tissues, dtype=np.float32)
        name_upper = name.upper()
        for i, t in enumerate(tissue_order):
            if t.upper() in name_upper:
                vec[i] = 1.0
                break
        return vec

    @staticmethod
    def _hash_feature(node_id: str, dim: int) -> np.ndarray:
        """
        Deterministic hash-based feature vector.
        Used as fallback when domain-specific features are unavailable.
        """
        seed = int.from_bytes(node_id.encode()[:8], "big") % (2**31)
        rng = np.random.default_rng(seed)
        feat = rng.normal(0, 0.1, size=dim).astype(np.float32)
        # Normalize
        norm = np.linalg.norm(feat)
        if norm > 0:
            feat /= norm
        return feat

    def default_feature(self, node_id: str, dim: int) -> np.ndarray:
        return self._default_feature(node_id, dim)

    def _default_feature(self, node_id: str, dim: int) -> np.ndarray:
        return self._hash_feature(node_id, dim)

    def load_from_tsv(self, triples_path: Path) -> None:
        """Load graph from a previously exported edges.tsv file."""
        if not triples_path.exists():
            raise FileNotFoundError(f"Triples file not found: {triples_path}")

        df = pd.read_csv(triples_path, sep="\t", dtype=str).fillna("")
        for _, row in tqdm(df.iterrows(), total=len(df), desc="Loading triples"):
            head = row["head"].strip()
            tail = row["tail"].strip()
            relation = row.get("relation", "related_to").strip()
            score = float(row.get("score", 1.0) or 1.0)
            head_name = row.get("head_name", head)
            tail_name = row.get("tail_name", tail)

            if not self.graph.has_node(head):
                self.graph.add_node(head, id=head, name=head_name, type="Unknown")
            if not self.graph.has_node(tail):
                self.graph.add_node(tail, id=tail, name=tail_name, type="Unknown")
            self.graph.add_edge(head, tail, relation=relation, score=score)

        logger.success(
            f"[GraphBuilder] Loaded {self.graph.number_of_nodes():,} nodes, "
            f"{self.graph.number_of_edges():,} edges from {triples_path}"
        )
