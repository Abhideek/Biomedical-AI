"""
src/entity_resolution.py
=========================
Biomedical entity resolution pipeline.

Capabilities:
  - UMLS/MeSH concept lookup (via BioPortal API when key provided)
  - Synonym resolution and merging
  - Fuzzy matching with rapidfuzz
  - Normalization (case folding, punctuation, acronym expansion)
  - Duplicate detection and entity merging
  - Outputs: data/processed/entity_mapping.csv

Public functions:
  resolve_entity(query, entity_type)  → EntityMatch
  merge_synonyms(entities)            → List[CanonicalEntity]
  create_mapping_table(entities)      → pd.DataFrame

Usage:
    from src.entity_resolution import EntityResolver
    resolver = EntityResolver()
    match = resolver.resolve_entity("alzheimer's disease", "Disease")
    table = resolver.create_mapping_table()
    table.to_csv("data/processed/entity_mapping.csv", index=False)
"""

from __future__ import annotations

import csv
import re
import time
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import requests
from loguru import logger
from rapidfuzz import fuzz, process

# ══════════════════════════════════════════════════════════════════════════
# DATA CLASSES
# ══════════════════════════════════════════════════════════════════════════


@dataclass
class EntityMatch:
    """Result of resolving a query string to a canonical biomedical entity."""

    query: str
    canonical_id: str       # e.g. "Disease::MESH::D000544"
    canonical_name: str     # e.g. "Alzheimer's Disease"
    entity_type: str        # Drug | Disease | Gene | Tissue | Pathway | SideEffect
    confidence: float       # 0.0 – 1.0
    match_method: str       # exact | synonym | fuzzy | umls | mesh | fallback
    synonyms: List[str] = field(default_factory=list)
    source_db: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

    def is_confident(self, threshold: float = 0.7) -> bool:
        return self.confidence >= threshold


@dataclass
class CanonicalEntity:
    """A merged, deduplicated canonical biomedical entity."""

    canonical_id: str
    canonical_name: str
    entity_type: str
    synonyms: List[str] = field(default_factory=list)
    source_dbs: List[str] = field(default_factory=list)
    mesh_id: Optional[str] = None
    drugbank_id: Optional[str] = None
    ncbi_gene_id: Optional[str] = None
    umls_cui: Optional[str] = None

    def to_csv_row(self) -> Dict[str, str]:
        return {
            "id": self.canonical_id,
            "name": self.canonical_name,
            "type": self.entity_type,
        }


# ══════════════════════════════════════════════════════════════════════════
# SEED ENTITY DICTIONARIES
# ══════════════════════════════════════════════════════════════════════════

# Comprehensive seed vocabulary: canonical_id → (canonical_name, type, [synonyms])
SEED_ENTITIES: Dict[str, Tuple[str, str, List[str]]] = {
    # ── Drugs ──────────────────────────────────────────────────────────────
    "Compound::DRUGBANK::DB00945": ("Aspirin", "Drug", [
        "acetylsalicylic acid", "ASA", "aspirin", "acetylsalicylate"]),
    "Compound::DRUGBANK::DB00331": ("Metformin", "Drug", [
        "metformin", "glucophage", "dimethylbiguanide", "1,1-dimethylbiguanide"]),
    "Compound::DRUGBANK::DB00641": ("Simvastatin", "Drug", [
        "simvastatin", "zocor", "simvacor"]),
    "Compound::DRUGBANK::DB01098": ("Rosuvastatin", "Drug", [
        "rosuvastatin", "crestor"]),
    "Compound::DRUGBANK::DB00682": ("Warfarin", "Drug", [
        "warfarin", "coumadin", "jantoven"]),
    "Compound::DRUGBANK::DB00619": ("Imatinib", "Drug", [
        "imatinib", "gleevec", "glivec", "STI571"]),
    "Compound::DRUGBANK::DB00993": ("Azathioprine", "Drug", [
        "azathioprine", "imuran", "azasan"]),
    "Compound::DRUGBANK::DB01234": ("Dexamethasone", "Drug", [
        "dexamethasone", "decadron", "dexasone"]),
    "Compound::DRUGBANK::DB00563": ("Methotrexate", "Drug", [
        "methotrexate", "MTX", "amethopterin"]),
    "Compound::DRUGBANK::DB01229": ("Paclitaxel", "Drug", [
        "paclitaxel", "taxol"]),
    "Compound::DRUGBANK::DB00693": ("Fluorouracil", "Drug", [
        "fluorouracil", "5-FU", "5-fluorouracil", "efudex"]),
    "Compound::DRUGBANK::DB00530": ("Erlotinib", "Drug", [
        "erlotinib", "tarceva"]),
    "Compound::DRUGBANK::DB01009": ("Tamoxifen", "Drug", [
        "tamoxifen", "nolvadex", "soltamox"]),
    "Compound::DRUGBANK::DB01006": ("Letrozole", "Drug", [
        "letrozole", "femara"]),
    "Compound::DRUGBANK::DB00674": ("Galantamine", "Drug", [
        "galantamine", "reminyl", "razadyne"]),
    "Compound::DRUGBANK::DB01043": ("Memantine", "Drug", [
        "memantine", "namenda", "axura"]),
    "Compound::DRUGBANK::DB00277": ("Rivastigmine", "Drug", [
        "rivastigmine", "exelon"]),
    "Compound::DRUGBANK::DB00413": ("Pramipexole", "Drug", [
        "pramipexole", "mirapex"]),
    "Compound::DRUGBANK::DB00275": ("Levodopa", "Drug", [
        "levodopa", "L-DOPA", "dopar", "larodopa"]),
    "Compound::DRUGBANK::DB01590": ("Lisinopril", "Drug", [
        "lisinopril", "zestril", "prinivil"]),
    "Compound::DRUGBANK::DB00612": ("Bisoprolol", "Drug", [
        "bisoprolol", "zebeta", "monocor"]),
    "Compound::DRUGBANK::DB00234": ("Amlodipine", "Drug", [
        "amlodipine", "norvasc", "amlor"]),
    "Compound::DRUGBANK::DB00502": ("Haloperidol", "Drug", [
        "haloperidol", "haldol"]),
    "Compound::DRUGBANK::DB00734": ("Risperidone", "Drug", [
        "risperidone", "risperdal"]),
    "Compound::DRUGBANK::DB01175": ("Escitalopram", "Drug", [
        "escitalopram", "lexapro", "cipralex"]),
    "Compound::DRUGBANK::DB00472": ("Fluoxetine", "Drug", [
        "fluoxetine", "prozac", "sarafem"]),
    "Compound::DRUGBANK::DB00344": ("Venlafaxine", "Drug", [
        "venlafaxine", "effexor"]),
    "Compound::DRUGBANK::DB14761": ("Remdesivir", "Drug", [
        "remdesivir", "GS-5734", "veklury"]),
    "Compound::DRUGBANK::DB00460": ("Doxorubicin", "Drug", [
        "doxorubicin", "adriamycin"]),
    "Compound::DRUGBANK::DB00482": ("Celecoxib", "Drug", [
        "celecoxib", "celebrex"]),
    "Compound::DRUGBANK::DB00316": ("Acetaminophen", "Drug", [
        "acetaminophen", "paracetamol", "tylenol", "APAP"]),
    "Compound::DRUGBANK::DB00608": ("Chloroquine", "Drug", [
        "chloroquine", "aralen"]),
    "Compound::DRUGBANK::DB01248": ("Docetaxel", "Drug", [
        "docetaxel", "taxotere"]),
    "Compound::DRUGBANK::DB01268": ("Sunitinib", "Drug", [
        "sunitinib", "sutent"]),
    "Compound::DRUGBANK::DB08913": ("Dapagliflozin", "Drug", [
        "dapagliflozin", "farxiga", "forxiga"]),
    "Compound::DRUGBANK::DB06203": ("Sitagliptin", "Drug", [
        "sitagliptin", "januvia"]),
    "Compound::DRUGBANK::DB00877": ("Sirolimus", "Drug", [
        "sirolimus", "rapamycin", "rapamune"]),

    # ── Diseases ──────────────────────────────────────────────────────────
    "Disease::MESH::D000544": ("Alzheimer's Disease", "Disease", [
        "alzheimer's disease", "alzheimer disease", "AD", "senile dementia",
        "presenile dementia", "alzheimers"]),
    "Disease::MESH::D010300": ("Parkinson's Disease", "Disease", [
        "parkinson's disease", "parkinson disease", "PD", "shaking palsy",
        "paralysis agitans", "parkinsons"]),
    "Disease::MESH::D003920": ("Type 2 Diabetes Mellitus", "Disease", [
        "type 2 diabetes", "type 2 diabetes mellitus", "T2DM",
        "non-insulin-dependent diabetes", "NIDDM", "adult-onset diabetes"]),
    "Disease::MESH::D001943": ("Breast Cancer", "Disease", [
        "breast cancer", "breast carcinoma", "breast neoplasm",
        "mammary cancer", "mammary carcinoma"]),
    "Disease::MESH::D008175": ("Lung Cancer", "Disease", [
        "lung cancer", "lung carcinoma", "lung neoplasm",
        "pulmonary cancer", "NSCLC", "SCLC"]),
    "Disease::MESH::D006333": ("Heart Failure", "Disease", [
        "heart failure", "cardiac failure", "congestive heart failure",
        "CHF", "cardiac insufficiency"]),
    "Disease::MESH::D009103": ("Multiple Sclerosis", "Disease", [
        "multiple sclerosis", "MS", "disseminated sclerosis"]),
    "Disease::MESH::D001172": ("Rheumatoid Arthritis", "Disease", [
        "rheumatoid arthritis", "RA", "rheumatism"]),
    "Disease::MESH::D012559": ("Schizophrenia", "Disease", [
        "schizophrenia", "dementia praecox"]),
    "Disease::MESH::D003866": ("Depression", "Disease", [
        "depression", "major depressive disorder", "MDD", "clinical depression",
        "unipolar depression"]),
    "Disease::MESH::C000657245": ("COVID-19", "Disease", [
        "COVID-19", "SARS-CoV-2 infection", "coronavirus disease 2019"]),
    "Disease::MESH::D011471": ("Prostate Cancer", "Disease", [
        "prostate cancer", "prostate carcinoma", "prostatic neoplasm"]),
    "Disease::MESH::D015179": ("Colorectal Cancer", "Disease", [
        "colorectal cancer", "colon cancer", "rectal cancer", "CRC",
        "colorectal carcinoma", "colon carcinoma"]),
    "Disease::MESH::D009765": ("Obesity", "Disease", [
        "obesity", "overweight", "adiposity", "morbid obesity"]),
    "Disease::MESH::D006973": ("Hypertension", "Disease", [
        "hypertension", "high blood pressure", "arterial hypertension",
        "elevated blood pressure"]),
    "Disease::MESH::D020246": ("Stroke", "Disease", [
        "stroke", "cerebrovascular accident", "CVA", "cerebral infarction"]),
    "Disease::MESH::D003093": ("Colitis, Ulcerative", "Disease", [
        "ulcerative colitis", "UC", "inflammatory bowel disease"]),
    "Disease::MESH::D006509": ("Hepatitis B", "Disease", [
        "hepatitis B", "HBV infection", "hepatitis B virus"]),
    "Disease::MESH::D007239": ("Infection", "Disease", [
        "infection", "bacterial infection", "viral infection"]),
    "Disease::MESH::D010146": ("Pain", "Disease", [
        "pain", "chronic pain", "neuropathic pain", "acute pain"]),

    # ── Genes ──────────────────────────────────────────────────────────────
    "Gene::NCBI::351": ("APP", "Gene", [
        "APP", "amyloid precursor protein", "AAA", "ABPP"]),
    "Gene::NCBI::5663": ("PSEN1", "Gene", [
        "PSEN1", "presenilin 1", "AD3", "S182"]),
    "Gene::NCBI::5664": ("PSEN2", "Gene", [
        "PSEN2", "presenilin 2", "AD4", "STM2"]),
    "Gene::NCBI::558": ("AXL", "Gene", ["AXL", "UFO"]),
    "Gene::NCBI::25": ("ABL1", "Gene", ["ABL1", "ABL", "JTK7"]),
    "Gene::NCBI::596": ("BCL2", "Gene", ["BCL2", "Bcl-2"]),
    "Gene::NCBI::672": ("BRCA1", "Gene", ["BRCA1", "FANCS", "RNF53"]),
    "Gene::NCBI::675": ("BRCA2", "Gene", ["BRCA2", "FANCD1"]),
    "Gene::NCBI::1956": ("EGFR", "Gene", [
        "EGFR", "HER1", "ERBB1", "epidermal growth factor receptor"]),
    "Gene::NCBI::3845": ("KRAS", "Gene", ["KRAS", "RASK2", "KI-RAS"]),
    "Gene::NCBI::7157": ("TP53", "Gene", ["TP53", "p53", "TRP53"]),
    "Gene::NCBI::207": ("AKT1", "Gene", ["AKT1", "AKT", "PKB", "PRKBA"]),
    "Gene::NCBI::2475": ("MTOR", "Gene", ["MTOR", "mTOR", "FRAP", "RAFT1"]),
    "Gene::NCBI::5728": ("PTEN", "Gene", ["PTEN", "MMAC1", "TEP1"]),
    "Gene::NCBI::4609": ("MYC", "Gene", ["MYC", "c-Myc", "MYCC"]),
    "Gene::NCBI::7124": ("TNF", "Gene", [
        "TNF", "TNF-alpha", "TNFSF2", "tumor necrosis factor"]),
    "Gene::NCBI::3569": ("IL6", "Gene", ["IL6", "interleukin-6", "BSF2", "HGF"]),
    "Gene::NCBI::7040": ("TGFB1", "Gene", [
        "TGFB1", "TGF-beta1", "TGF-β1", "transforming growth factor beta 1"]),
    "Gene::NCBI::6714": ("SRC", "Gene", ["SRC", "c-Src", "ASV"]),
    "Gene::NCBI::6850": ("SYK", "Gene", ["SYK", "spleen tyrosine kinase"]),
    "Gene::NCBI::1019": ("CDK4", "Gene", ["CDK4", "CMM3", "PSK-J3"]),
    "Gene::NCBI::1021": ("CDK6", "Gene", ["CDK6"]),
    "Gene::NCBI::2099": ("ESR1", "Gene", [
        "ESR1", "ER-alpha", "ERα", "estrogen receptor 1"]),
    "Gene::NCBI::2100": ("ESR2", "Gene", [
        "ESR2", "ER-beta", "ERβ", "estrogen receptor 2"]),
    "Gene::NCBI::6929": ("HBB", "Gene", ["HBB", "hemoglobin beta", "beta-globin"]),
    "Gene::NCBI::4846": ("NOS3", "Gene", ["NOS3", "eNOS", "ENOS"]),
    "Gene::NCBI::3791": ("KDR", "Gene", ["KDR", "VEGFR2", "FLK1"]),
    "Gene::NCBI::7422": ("VEGFA", "Gene", [
        "VEGFA", "VEGF", "VPF", "vascular endothelial growth factor A"]),
    "Gene::NCBI::2308": ("FOXO1", "Gene", ["FOXO1", "FKHR", "FOXO1A"]),
    "Gene::NCBI::5295": ("PIK3CA", "Gene", ["PIK3CA", "PI3K", "p110alpha"]),
    "Gene::NCBI::5566": ("PRKAA1", "Gene", ["PRKAA1", "AMPKα1", "AMPK"]),
    "Gene::NCBI::3643": ("INSR", "Gene", ["INSR", "insulin receptor", "HHF5"]),
    "Gene::NCBI::3476": ("IGFBP1", "Gene", ["IGFBP1", "IBP1"]),
    "Gene::NCBI::4613": ("MYCN", "Gene", ["MYCN", "N-Myc", "NMYC"]),
    "Gene::NCBI::10q23": ("LRRK2", "Gene", ["LRRK2", "dardarin", "PARK8"]),
    "Gene::NCBI::65018": ("PINK1", "Gene", ["PINK1", "PARK6"]),
    "Gene::NCBI::6622": ("SNCA", "Gene", [
        "SNCA", "alpha-synuclein", "NACP", "PARK1"]),
    "Gene::NCBI::4137": ("MAPT", "Gene", ["MAPT", "tau", "MAPTL"]),
    "Gene::NCBI::348": ("APOE", "Gene", [
        "APOE", "ApoE", "apolipoprotein E", "AD2"]),
    "Gene::NCBI::9": ("NAT1", "Gene", ["NAT1"]),
    "Gene::NCBI::3930": ("LBR", "Gene", ["LBR"]),
    "Gene::NCBI::5602": ("MAPK10", "Gene", ["MAPK10", "JNK3", "SAPK"]),
    "Gene::NCBI::5894": ("RAF1", "Gene", ["RAF1", "c-Raf", "CRAF"]),
    "Gene::NCBI::4233": ("MET", "Gene", ["MET", "c-Met", "HGFR"]),
    "Gene::NCBI::1499": ("CTNNB1", "Gene", ["CTNNB1", "beta-catenin", "CTNNB"]),
    "Gene::NCBI::3091": ("HIF1A", "Gene", [
        "HIF1A", "HIF-1alpha", "MOP1", "hypoxia inducible factor 1"]),
}


# ══════════════════════════════════════════════════════════════════════════
# SYNONYM NORMALIZATION
# ══════════════════════════════════════════════════════════════════════════

def normalize_text(text: str) -> str:
    """Normalize biomedical entity text for matching."""
    # Unicode normalize (NFD then ASCII)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower().strip()
    # Remove possessives
    text = re.sub(r"'s\b", "", text)
    # Normalize hyphens and special chars
    text = re.sub(r"[-–—]", " ", text)
    text = re.sub(r"[^\w\s]", " ", text)
    # Collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ══════════════════════════════════════════════════════════════════════════
# ENTITY RESOLVER
# ══════════════════════════════════════════════════════════════════════════


class EntityResolver:
    """
    Resolves biomedical entity strings to canonical IDs.

    Resolution order:
      1. Exact match (canonical name or synonym, case-insensitive)
      2. Normalized text exact match
      3. UMLS/MeSH API lookup (if API key configured)
      4. rapidfuzz fuzzy match (threshold-based)
      5. Fallback (generate a stub canonical ID)
    """

    FUZZY_THRESHOLD = 80   # minimum rapidfuzz score (0–100)

    def __init__(
        self,
        entity_mapping_path: Optional[Path] = None,
        bioportal_api_key: str = "",
    ):
        from config import settings as _settings
        self._mapping_path = entity_mapping_path or Path(_settings.entity_mapping_path)
        self._bioportal_api_key = bioportal_api_key

        # Primary index: normalized_name → canonical_id
        self._name_to_id: Dict[str, str] = {}
        # Secondary index: canonical_id → CanonicalEntity
        self._entities: Dict[str, CanonicalEntity] = {}

        self._load_seed_entities()
        self._load_mapping_csv()

    # ------------------------------------------------------------------
    # Initialization

    def _load_seed_entities(self) -> None:
        """Load built-in seed vocabulary."""
        for canon_id, (name, etype, synonyms) in SEED_ENTITIES.items():
            entity = CanonicalEntity(
                canonical_id=canon_id,
                canonical_name=name,
                entity_type=etype,
                synonyms=synonyms,
                source_dbs=["seed"],
            )
            self._entities[canon_id] = entity

            # Index all synonyms
            for syn in [name] + synonyms:
                norm = normalize_text(syn)
                if norm and norm not in self._name_to_id:
                    self._name_to_id[norm] = canon_id

    def _load_mapping_csv(self) -> None:
        """Load existing entity_mapping.csv if present."""
        if not self._mapping_path.exists():
            return
        try:
            df = pd.read_csv(self._mapping_path, dtype=str).fillna("")
            for _, row in df.iterrows():
                cid = row.get("id", "").strip()
                name = row.get("name", "").strip()
                etype = row.get("type", "Unknown").strip()
                if not cid or not name:
                    continue
                if cid not in self._entities:
                    self._entities[cid] = CanonicalEntity(
                        canonical_id=cid,
                        canonical_name=name,
                        entity_type=etype,
                    )
                norm = normalize_text(name)
                if norm and norm not in self._name_to_id:
                    self._name_to_id[norm] = cid

            logger.info(f"[EntityResolver] Loaded {len(df)} entities from {self._mapping_path}")
        except Exception as e:
            logger.warning(f"[EntityResolver] Could not load mapping CSV: {e}")

    # ------------------------------------------------------------------
    # PUBLIC API

    def resolve_entity(self, query: str, entity_type: str = "") -> EntityMatch:
        """
        Resolve a query string to a canonical EntityMatch.

        Args:
            query:       Free-text entity name (e.g. "alzheimer's disease")
            entity_type: Hint for lookup (Drug | Disease | Gene | ...)

        Returns:
            EntityMatch with canonical_id, name, confidence, method
        """
        if not query or not query.strip():
            return self._fallback_match(query, entity_type, "empty_query")

        norm_query = normalize_text(query)

        # 1. Exact match
        if norm_query in self._name_to_id:
            cid = self._name_to_id[norm_query]
            entity = self._entities[cid]
            return EntityMatch(
                query=query,
                canonical_id=cid,
                canonical_name=entity.canonical_name,
                entity_type=entity.entity_type or entity_type,
                confidence=1.0,
                match_method="exact",
                synonyms=entity.synonyms,
            )

        # 2. Type-filtered exact match
        type_filtered = {
            k: v for k, v in self._name_to_id.items()
            if not entity_type
            or self._entities.get(v, CanonicalEntity("", "", "")).entity_type == entity_type
        }

        # 3. UMLS/MeSH API lookup
        if self._bioportal_api_key:
            api_match = self._lookup_bioportal(query, entity_type)
            if api_match and api_match.confidence >= 0.8:
                return api_match

        # 4. Fuzzy match using rapidfuzz
        if type_filtered:
            best = process.extractOne(
                norm_query,
                list(type_filtered.keys()),
                scorer=fuzz.WRatio,
                score_cutoff=self.FUZZY_THRESHOLD,
            )
            if best:
                matched_norm, score, _ = best
                cid = type_filtered[matched_norm]
                entity = self._entities[cid]
                return EntityMatch(
                    query=query,
                    canonical_id=cid,
                    canonical_name=entity.canonical_name,
                    entity_type=entity.entity_type or entity_type,
                    confidence=score / 100.0,
                    match_method="fuzzy",
                    synonyms=entity.synonyms,
                )

        # 5. Fallback
        return self._fallback_match(query, entity_type, "no_match")

    def merge_synonyms(
        self, entities: List[Dict[str, str]]
    ) -> List[CanonicalEntity]:
        """
        Merge a list of entity dicts into deduplicated CanonicalEntity objects.

        Input dicts must have keys: id, name, type
        Returns merged list where similar entries are consolidated.
        """
        # Group by canonical_id
        groups: Dict[str, List[Dict[str, str]]] = defaultdict(list)
        for entity in entities:
            eid = entity.get("id", "")
            if eid:
                groups[eid].append(entity)

        merged: List[CanonicalEntity] = []
        for cid, group in groups.items():
            names = list({e.get("name", "") for e in group if e.get("name")})
            etype = group[0].get("type", "Unknown")
            canonical_name = names[0]

            # Check if this entity exists in our index
            if cid in self._entities:
                existing = self._entities[cid]
                canonical_name = existing.canonical_name
                all_synonyms = list(set(existing.synonyms + names[1:]))
            else:
                all_synonyms = names[1:]

            merged.append(CanonicalEntity(
                canonical_id=cid,
                canonical_name=canonical_name,
                entity_type=etype,
                synonyms=all_synonyms,
            ))

        # Cross-group merging: find near-duplicate canonical names
        merged = self._cross_merge(merged)
        return merged

    def create_mapping_table(
        self,
        additional_ids: Optional[List[str]] = None,
        save: bool = True,
    ) -> pd.DataFrame:
        """
        Build the entity_mapping.csv DataFrame.
        Columns: id, name, type

        Args:
            additional_ids: Extra entity IDs to register (from graph edges)
            save:           Write to data/processed/entity_mapping.csv
        """
        # Start from seed
        rows = []
        for cid, entity in self._entities.items():
            rows.append({
                "id": cid,
                "name": entity.canonical_name,
                "type": entity.entity_type,
            })

        # Register additional edge-derived IDs
        if additional_ids:
            for eid in additional_ids:
                if eid not in self._entities:
                    # Parse ID format: "Type::DB::value"
                    parsed_name, parsed_type = self._parse_raw_id(eid)
                    rows.append({
                        "id": eid,
                        "name": parsed_name,
                        "type": parsed_type,
                    })

        df = pd.DataFrame(rows).drop_duplicates(subset=["id"])
        df = df.sort_values(["type", "name"]).reset_index(drop=True)

        # Validate: check for missing names / IDs
        missing_names = df[df["name"].str.strip() == ""].shape[0]
        missing_ids = df[df["id"].str.strip() == ""].shape[0]
        if missing_names:
            logger.warning(f"[EntityResolver] {missing_names} entities have empty names")
        if missing_ids:
            logger.warning(f"[EntityResolver] {missing_ids} entities have empty IDs")

        if save:
            self._mapping_path.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(self._mapping_path, index=False)
            logger.success(
                f"[EntityResolver] Saved {len(df)} entities → {self._mapping_path}"
            )

        return df

    def get_name(self, entity_id: str) -> str:
        """Return human-readable name for an entity ID. Returns ID itself if not found."""
        if entity_id in self._entities:
            return self._entities[entity_id].canonical_name
        # Try to parse it
        name, _ = self._parse_raw_id(entity_id)
        return name

    def get_all_entity_ids(self) -> List[str]:
        return list(self._entities.keys())

    def get_entities_by_type(self, entity_type: str) -> List[CanonicalEntity]:
        return [e for e in self._entities.values() if e.entity_type == entity_type]

    def register_entity(
        self,
        canonical_id: str,
        canonical_name: str,
        entity_type: str,
        synonyms: Optional[List[str]] = None,
    ) -> None:
        """Register a new entity into the resolver index."""
        entity = CanonicalEntity(
            canonical_id=canonical_id,
            canonical_name=canonical_name,
            entity_type=entity_type,
            synonyms=synonyms or [],
        )
        self._entities[canonical_id] = entity
        for syn in [canonical_name] + (synonyms or []):
            norm = normalize_text(syn)
            if norm and norm not in self._name_to_id:
                self._name_to_id[norm] = canonical_id

    # ------------------------------------------------------------------
    # Private helpers

    def _fallback_match(
        self, query: str, entity_type: str, reason: str
    ) -> EntityMatch:
        """Generate a stub match when no real match found."""
        stub_id = (
            f"{entity_type or 'Unknown'}::NAME::"
            + re.sub(r"\W+", "_", query.strip().title())
        )
        return EntityMatch(
            query=query,
            canonical_id=stub_id,
            canonical_name=query.strip().title(),
            entity_type=entity_type or "Unknown",
            confidence=0.1,
            match_method=f"fallback:{reason}",
        )

    def _lookup_bioportal(self, query: str, entity_type: str) -> Optional[EntityMatch]:
        """
        Look up entity in BioPortal ontology search API.
        Requires: BIOPORTAL_API_KEY env variable.

        Ontologies used:
          - MESH (Medical Subject Headings) for diseases
          - CHEBI, DRUGBANK for drugs
          - HGNC, NCBI for genes
        """
        ontology_map = {
            "Disease": "MESH,DOID",
            "Drug": "CHEBI",
            "Gene": "HGNC",
        }
        ontologies = ontology_map.get(entity_type, "MESH")
        url = "https://data.bioontology.org/search"
        params = {
            "q": query,
            "ontologies": ontologies,
            "exact_match": "false",
            "require_definition": "false",
            "include": "prefLabel,synonym",
            "apikey": self._bioportal_api_key,
            "pagesize": 1,
        }
        try:
            resp = requests.get(url, params=params, timeout=15)
            if resp.status_code != 200:
                return None
            data = resp.json()
            results = data.get("collection", [])
            if not results:
                return None

            top = results[0]
            pref_label = top.get("prefLabel", query)
            ont_id = top.get("@id", "")
            # Extract MESH ID from URI
            mesh_id = ont_id.split("/")[-1] if "/" in ont_id else ont_id
            canonical_id = f"{entity_type}::MESH::{mesh_id}"

            # Register in our index
            synonyms = top.get("synonym", [])
            self.register_entity(canonical_id, pref_label, entity_type, synonyms)

            return EntityMatch(
                query=query,
                canonical_id=canonical_id,
                canonical_name=pref_label,
                entity_type=entity_type,
                confidence=0.9,
                match_method="bioportal",
                synonyms=synonyms[:5],
            )
        except Exception as e:
            logger.debug(f"[EntityResolver] BioPortal error: {e}")
            return None

    def _parse_raw_id(self, entity_id: str) -> Tuple[str, str]:
        """
        Parse raw DRKG-format IDs to (human_readable_name, type).

        Examples:
          "Compound::DRUGBANK::DB00945" → ("DB00945", "Drug")
          "Disease::MESH::D000544"       → ("D000544", "Disease")
          "Gene::NCBI::351"              → ("351", "Gene")
          "Gene::SYMBOL::TP53"           → ("TP53", "Gene")
        """
        parts = entity_id.split("::")
        if len(parts) < 2:
            return entity_id, "Unknown"

        raw_type = parts[0]
        value = parts[-1]

        type_map = {
            "Compound": "Drug",
            "Drug": "Drug",
            "Disease": "Disease",
            "Gene": "Gene",
            "Protein": "Gene",
            "Tissue": "Tissue",
            "Pathway": "Pathway",
            "SideEffect": "SideEffect",
            "PharmacologicClass": "Drug",
        }
        etype = type_map.get(raw_type, raw_type)

        # Try to find a known name
        if entity_id in self._entities:
            return self._entities[entity_id].canonical_name, etype

        return value, etype

    def _cross_merge(self, entities: List[CanonicalEntity]) -> List[CanonicalEntity]:
        """
        Merge entities with very similar canonical names (>95 fuzzy score).
        Deduplicates cross-database duplicates.
        """
        # Index by entity type
        by_type: Dict[str, List[CanonicalEntity]] = defaultdict(list)
        for e in entities:
            by_type[e.entity_type].append(e)

        merged_all = []
        for etype, group in by_type.items():
            seen_ids: set = set()
            for entity in group:
                if entity.canonical_id in seen_ids:
                    continue
                # Check against all already-merged entities of same type
                norm = normalize_text(entity.canonical_name)
                found_duplicate = False
                for merged in merged_all:
                    if merged.entity_type != etype:
                        continue
                    if fuzz.ratio(norm, normalize_text(merged.canonical_name)) >= 95:
                        # Merge synonyms
                        merged.synonyms = list(set(
                            merged.synonyms + [entity.canonical_name] + entity.synonyms
                        ))
                        found_duplicate = True
                        break
                if not found_duplicate:
                    merged_all.append(entity)
                    seen_ids.add(entity.canonical_id)

        return merged_all

    def validate_mapping(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Run quality checks on the entity mapping DataFrame.
        Returns a report dict.
        """
        issues = {
            "missing_id": df[df["id"].str.strip() == ""].shape[0],
            "missing_name": df[df["name"].str.strip() == ""].shape[0],
            "duplicate_ids": df.duplicated(subset=["id"]).sum(),
            "duplicate_names": df.duplicated(subset=["name", "type"]).sum(),
            "unknown_type": df[~df["type"].isin(
                ["Drug", "Disease", "Gene", "Tissue", "Pathway", "SideEffect", "Unknown"]
            )].shape[0],
            "total": len(df),
            "by_type": df["type"].value_counts().to_dict(),
        }

        if issues["missing_id"] > 0:
            logger.warning(f"[EntityResolver] {issues['missing_id']} rows with missing ID")
        if issues["missing_name"] > 0:
            logger.warning(f"[EntityResolver] {issues['missing_name']} rows with missing name")
        if issues["duplicate_ids"] > 0:
            logger.warning(f"[EntityResolver] {issues['duplicate_ids']} duplicate IDs")

        logger.info(f"[EntityResolver] Mapping validation: {issues}")
        return issues


# ══════════════════════════════════════════════════════════════════════════
# CONVENIENCE FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════

_default_resolver: Optional[EntityResolver] = None


def _get_resolver() -> EntityResolver:
    global _default_resolver
    if _default_resolver is None:
        _default_resolver = EntityResolver()
    return _default_resolver


def resolve_entity(query: str, entity_type: str = "") -> EntityMatch:
    """Module-level convenience function."""
    return _get_resolver().resolve_entity(query, entity_type)


def merge_synonyms(entities: List[Dict[str, str]]) -> List[CanonicalEntity]:
    """Module-level convenience function."""
    return _get_resolver().merge_synonyms(entities)


def create_mapping_table(
    additional_ids: Optional[List[str]] = None,
    save: bool = True,
) -> pd.DataFrame:
    """Module-level convenience function."""
    return _get_resolver().create_mapping_table(additional_ids, save)
