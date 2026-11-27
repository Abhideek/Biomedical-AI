"""
src/data_loader.py
==================
Configurable data loaders and adapters for all supported biomedical datasets.

Supported sources:
  - DrugBank        (requires free registration at drugbank.ca)
  - SIDER           (public, sideeffects.embl.de)
  - STRING          (public REST API, string-db.org)
  - CTD             (public, ctdbase.org)
  - GTEx            (public REST API, gtexportal.org)
  - Human Protein Atlas (public REST API, proteinatlas.org)
  - PubMed          (public, NCBI Entrez)
  - ClinicalTrials  (public REST API, clinicaltrials.gov/api)

All adapters emit BiomedicalRelationship objects with a standardized schema:
  source_id, source_type, relation, target_id, target_type, score, publication_year

Usage:
    from src.data_loader import DataLoader
    loader = DataLoader()
    relationships = loader.load_all()
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import os
import sys
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Generator, Iterator, List, Optional, Tuple
from urllib.parse import urlencode

import pandas as pd
import requests
from loguru import logger
from tqdm import tqdm

# ── project imports ────────────────────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import settings, cfg

# ══════════════════════════════════════════════════════════════════════════
# STANDARDIZED SCHEMA
# ══════════════════════════════════════════════════════════════════════════


@dataclass
class BiomedicalRelationship:
    """
    Canonical representation of a biomedical relationship triple.
    Every data source adapter must emit this type.
    """

    source_id: str
    source_type: str          # Drug | Gene | Disease | Protein | Tissue | Pathway
    relation: str             # treats | binds | inhibits | associated_with | etc.
    target_id: str
    target_type: str
    score: float = 1.0        # confidence/weight (0.0 – 1.0)
    publication_year: Optional[int] = None
    source_db: str = ""       # DrugBank | SIDER | STRING | CTD | GTEx | HPA | ...
    pmids: List[str] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_id": self.source_id,
            "source_type": self.source_type,
            "relation": self.relation,
            "target_id": self.target_id,
            "target_type": self.target_type,
            "score": self.score,
            "publication_year": self.publication_year,
            "source_db": self.source_db,
        }

    def triple_key(self) -> str:
        """Deterministic key for deduplication."""
        raw = f"{self.source_id}|{self.relation}|{self.target_id}"
        return hashlib.md5(raw.encode()).hexdigest()

    def is_valid(self) -> Tuple[bool, str]:
        """Validate the relationship. Returns (valid, reason)."""
        if not self.source_id or not self.source_id.strip():
            return False, "Empty source_id"
        if not self.target_id or not self.target_id.strip():
            return False, "Empty target_id"
        if not self.relation or not self.relation.strip():
            return False, "Empty relation"
        if self.source_id == self.target_id:
            return False, "Self-loop: source_id == target_id"
        if not (0.0 <= self.score <= 1.0):
            return False, f"Score out of range [0, 1]: {self.score}"
        return True, "OK"


# ══════════════════════════════════════════════════════════════════════════
# VALIDATION REPORT
# ══════════════════════════════════════════════════════════════════════════


@dataclass
class ValidationReport:
    total: int = 0
    valid: int = 0
    invalid: int = 0
    duplicates_removed: int = 0
    errors: List[Dict[str, str]] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def log_summary(self, source: str) -> None:
        logger.info(
            f"[{source}] Validation summary: "
            f"total={self.total}, valid={self.valid}, "
            f"invalid={self.invalid}, duplicates_removed={self.duplicates_removed}"
        )
        if self.errors:
            logger.warning(f"[{source}] First 5 errors: {self.errors[:5]}")


# ══════════════════════════════════════════════════════════════════════════
# ABSTRACT BASE ADAPTER
# ══════════════════════════════════════════════════════════════════════════


class DatasetAdapter(ABC):
    """Base class for all biomedical dataset adapters."""

    NAME: str = "abstract"
    REQUIRES_CREDENTIALS: bool = False

    def __init__(self, raw_dir: Path, processed_dir: Path):
        self.raw_dir = raw_dir
        self.processed_dir = processed_dir
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)

    @abstractmethod
    def load(self) -> List[BiomedicalRelationship]:
        """Load and return standardized relationships."""
        ...

    def validate(
        self, relationships: List[BiomedicalRelationship]
    ) -> Tuple[List[BiomedicalRelationship], ValidationReport]:
        """
        Validate relationships:
        - Remove invalid triples
        - Deduplicate
        Returns (clean_list, report)
        """
        report = ValidationReport(total=len(relationships))
        seen_keys: set = set()
        clean: List[BiomedicalRelationship] = []

        for rel in relationships:
            valid, reason = rel.is_valid()
            if not valid:
                report.invalid += 1
                report.errors.append(
                    {"source_id": rel.source_id, "relation": rel.relation,
                     "target_id": rel.target_id, "reason": reason}
                )
                continue

            key = rel.triple_key()
            if key in seen_keys:
                report.duplicates_removed += 1
                continue

            seen_keys.add(key)
            clean.append(rel)
            report.valid += 1

        report.log_summary(self.NAME)
        return clean, report

    @staticmethod
    def _download(url: str, dest: Path, desc: str = "") -> Path:
        """Download a URL to dest with progress bar."""
        if dest.exists():
            logger.debug(f"Already downloaded: {dest.name}")
            return dest

        logger.info(f"Downloading {desc or url} → {dest}")
        resp = requests.get(url, stream=True, timeout=120)
        resp.raise_for_status()
        total = int(resp.headers.get("content-length", 0))

        with open(dest, "wb") as f, tqdm(
            desc=desc or dest.name,
            total=total,
            unit="B",
            unit_scale=True,
            unit_divisor=1024,
        ) as bar:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
                bar.update(len(chunk))

        logger.success(f"Downloaded: {dest}")
        return dest

    @staticmethod
    def _normalize_score(value: float, min_val: float = 0.0, max_val: float = 1000.0) -> float:
        """Normalize a score to [0, 1]."""
        if max_val == min_val:
            return 1.0
        return max(0.0, min(1.0, (value - min_val) / (max_val - min_val)))


# ══════════════════════════════════════════════════════════════════════════
# DRUGBANK ADAPTER
# ══════════════════════════════════════════════════════════════════════════


class DrugBankAdapter(DatasetAdapter):
    """
    DrugBank adapter.

    ⚠️  DrugBank full database requires free registration:
        https://go.drugbank.com/releases/latest

    Download 'drugbank_all_full_database.xml.gz' and place it at:
        data/raw/drugbank_full.xml.gz

    If the file is absent, this adapter loads the public vocabulary
    (drug names + IDs only, no interaction data).
    """

    NAME = "DrugBank"
    REQUIRES_CREDENTIALS = True  # for full DB; public vocab is free

    # Public vocabulary (no registration required)
    PUBLIC_VOCAB_URL = (
        "https://go.drugbank.com/releases/5-1-12/downloads/all-drugbank-vocabulary"
    )
    # Relation types from DrugBank
    INTERACTION_TYPES = {
        "carrier": "carried_by",
        "enzyme": "metabolized_by",
        "target": "binds",
        "transporter": "transported_by",
    }

    def load(self) -> List[BiomedicalRelationship]:
        full_db = self.raw_dir / "drugbank_full.xml.gz"
        vocab_csv = self.raw_dir / "drugbank_vocabulary.csv"

        if full_db.exists():
            logger.info("[DrugBank] Loading full XML database …")
            return self._load_full_xml(full_db)
        else:
            logger.warning(
                "[DrugBank] Full database not found at data/raw/drugbank_full.xml.gz. "
                "Loading public vocabulary (drug names only, no interactions). "
                "Register at https://go.drugbank.com to get the full database."
            )
            return self._load_public_vocab(vocab_csv)

    def _load_full_xml(self, path: Path) -> List[BiomedicalRelationship]:
        """Parse DrugBank XML for drug-target interactions."""
        try:
            import xml.etree.ElementTree as ET
        except ImportError:
            logger.error("xml.etree not available")
            return []

        rels: List[BiomedicalRelationship] = []
        ns = {"db": "http://www.drugbank.ca"}

        logger.info("[DrugBank] Parsing XML (this may take a few minutes) …")
        with gzip.open(path, "rb") as f:
            tree = ET.parse(f)
        root = tree.getroot()

        for drug_elem in tqdm(root.findall("db:drug", ns), desc="DrugBank drugs"):
            drug_id_elem = drug_elem.find("db:drugbank-id[@primary='true']", ns)
            if drug_id_elem is None:
                continue
            drug_id = f"Compound::DRUGBANK::{drug_id_elem.text}"
            drug_name = (drug_elem.find("db:name", ns) or {}).text or ""

            # Drug-target interactions
            for category, relation_type in self.INTERACTION_TYPES.items():
                section = drug_elem.find(f"db:{category}s", ns)
                if section is None:
                    continue
                for entity in section.findall(f"db:{category}", ns):
                    gene_elem = entity.find("db:gene-name", ns)
                    uniprot_elems = entity.findall(
                        "db:polypeptide/db:external-identifiers/db:external-identifier"
                        "[db:resource='UniProtKB']/db:identifier",
                        ns,
                    )
                    gene_id = (
                        f"Gene::UNIPROT::{uniprot_elems[0].text}"
                        if uniprot_elems
                        else f"Gene::SYMBOL::{(gene_elem.text or 'UNK')}"
                    )

                    rels.append(BiomedicalRelationship(
                        source_id=drug_id,
                        source_type="Drug",
                        relation=relation_type,
                        target_id=gene_id,
                        target_type="Gene",
                        score=1.0,
                        source_db="DrugBank",
                    ))

            # Drug-drug interactions
            ddi_section = drug_elem.find("db:drug-interactions", ns)
            if ddi_section is not None:
                for ddi in ddi_section.findall("db:drug-interaction", ns):
                    target_id_elem = ddi.find("db:drugbank-id", ns)
                    if target_id_elem is not None:
                        rels.append(BiomedicalRelationship(
                            source_id=drug_id,
                            source_type="Drug",
                            relation="interacts_with",
                            target_id=f"Compound::DRUGBANK::{target_id_elem.text}",
                            target_type="Drug",
                            score=1.0,
                            source_db="DrugBank",
                        ))

        logger.success(f"[DrugBank] Loaded {len(rels):,} relationships from full XML")
        clean, _ = self.validate(rels)
        return clean

    def _load_public_vocab(self, vocab_csv: Path) -> List[BiomedicalRelationship]:
        """
        Load public vocabulary CSV.
        This provides drug names/IDs but no interaction data.
        Relationships returned here are self-identifying stubs used for
        entity registration in the graph.
        """
        # Embedded seed vocabulary (subset; expanded by entity_resolution)
        seed_drugs = [
            ("DB00945", "Aspirin"),
            ("DB00331", "Metformin"),
            ("DB00641", "Simvastatin"),
            ("DB01098", "Rosuvastatin"),
            ("DB00682", "Warfarin"),
            ("DB00619", "Imatinib"),
            ("DB00993", "Azathioprine"),
            ("DB01234", "Dexamethasone"),
            ("DB00563", "Methotrexate"),
            ("DB01229", "Paclitaxel"),
            ("DB00693", "Fluorouracil"),
            ("DB00530", "Erlotinib"),
            ("DB01009", "Tamoxifen"),
            ("DB01006", "Letrozole"),
            ("DB00674", "Galantamine"),
            ("DB01043", "Memantine"),
            ("DB00277", "Rivastigmine"),
            ("DB00413", "Pramipexole"),
            ("DB00275", "Levodopa"),
            ("DB01590", "Lisinopril"),
            ("DB00612", "Bisoprolol"),
            ("DB00234", "Amlodipine"),
            ("DB00502", "Haloperidol"),
            ("DB00734", "Risperidone"),
            ("DB01175", "Escitalopram"),
            ("DB00472", "Fluoxetine"),
            ("DB00344", "Venlafaxine"),
            ("DB14761", "Remdesivir"),
            ("DB00877", "Sirolimus"),
            ("DB00460", "Doxorubicin"),
            ("DB00482", "Celecoxib"),
            ("DB00945", "Aspirin"),
            ("DB00316", "Acetaminophen"),
            ("DB00608", "Chloroquine"),
            ("DB01248", "Docetaxel"),
            ("DB01268", "Sunitinib"),
            ("DB08913", "Dapagliflozin"),
            ("DB06203", "Sitagliptin"),
        ]

        # If CSV exists, load it; otherwise use seed
        if vocab_csv.exists():
            df = pd.read_csv(vocab_csv, usecols=["DrugBank ID", "Common name"])
            drugs = [(row["DrugBank ID"], row["Common name"]) for _, row in df.iterrows()]
        else:
            drugs = seed_drugs

        # Return empty relationships (node registration happens in graph_builder)
        # Return stub self-relations so the nodes are registered
        rels = []
        logger.info(f"[DrugBank] Registered {len(drugs)} drugs from vocabulary")
        return rels


# ══════════════════════════════════════════════════════════════════════════
# SIDER ADAPTER
# ══════════════════════════════════════════════════════════════════════════


class SIDERAdapter(DatasetAdapter):
    """
    SIDER (Side Effect Resource) adapter.
    Public data: http://sideeffects.embl.de/

    Downloads:
      - meddra_all_se.tsv.gz   — drug compound ID → side effect (MedDRA)
      - meddra_freq.tsv.gz     — drug compound ID → side effect + frequency
    """

    NAME = "SIDER"

    MEDDRA_SE_URL = "http://sideeffects.embl.de/media/files/meddra_all_se.tsv.gz"
    MEDDRA_FREQ_URL = "http://sideeffects.embl.de/media/files/meddra_freq.tsv.gz"

    # SIDER compound ID → DrugBank ID mapping (CID → DB prefix)
    # SIDER uses PubChem CIDs; we map them where possible
    FREQ_THRESHOLD = 0.01  # Keep side effects reported in >1% of patients

    def load(self) -> List[BiomedicalRelationship]:
        rels: List[BiomedicalRelationship] = []

        se_path = self.raw_dir / "sider_meddra_all_se.tsv.gz"
        freq_path = self.raw_dir / "sider_meddra_freq.tsv.gz"

        # Try to download; gracefully skip if unavailable
        try:
            self._download(self.MEDDRA_SE_URL, se_path, "SIDER side effects")
        except Exception as e:
            logger.warning(f"[SIDER] Could not download main file: {e}. Using cached or skipping.")

        try:
            self._download(self.MEDDRA_FREQ_URL, freq_path, "SIDER frequencies")
        except Exception as e:
            logger.warning(f"[SIDER] Could not download frequency file: {e}")

        rels.extend(self._load_side_effects(se_path))
        rels.extend(self._load_frequencies(freq_path))

        clean, _ = self.validate(rels)
        return clean

    def _load_side_effects(self, path: Path) -> List[BiomedicalRelationship]:
        if not path.exists():
            logger.warning(f"[SIDER] Side effects file not found: {path}")
            return []

        rels = []
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt", encoding="utf-8", errors="ignore") as f:
            for line in tqdm(f, desc="SIDER side effects"):
                parts = line.strip().split("\t")
                if len(parts) < 8:
                    continue
                # Columns: stitch_id1, stitch_id2, umls_concept_id_label,
                #          meddra_concept_type, umls_concept_id_meddra,
                #          side_effect_name (optional)
                stitch_id = parts[1].strip()  # flat STITCH compound ID
                umls_id = parts[4].strip()
                se_name = parts[5].strip() if len(parts) > 5 else umls_id

                drug_id = f"Compound::STITCH::{stitch_id}"
                se_id = f"SideEffect::UMLS::{umls_id}"

                rels.append(BiomedicalRelationship(
                    source_id=drug_id,
                    source_type="Drug",
                    relation="has_side_effect",
                    target_id=se_id,
                    target_type="SideEffect",
                    score=1.0,
                    source_db="SIDER",
                    extra={"side_effect_name": se_name},
                ))
        logger.info(f"[SIDER] Loaded {len(rels):,} side effect relationships")
        return rels

    def _load_frequencies(self, path: Path) -> List[BiomedicalRelationship]:
        if not path.exists():
            return []

        rels = []
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt", encoding="utf-8", errors="ignore") as f:
            for line in tqdm(f, desc="SIDER frequencies"):
                parts = line.strip().split("\t")
                if len(parts) < 9:
                    continue
                stitch_id = parts[1].strip()
                umls_id = parts[4].strip()
                freq_lower = parts[6].strip()   # lower bound of frequency

                try:
                    score = float(freq_lower) if freq_lower else 0.0
                except ValueError:
                    score = 0.0

                if score < self.FREQ_THRESHOLD:
                    continue

                rels.append(BiomedicalRelationship(
                    source_id=f"Compound::STITCH::{stitch_id}",
                    source_type="Drug",
                    relation="has_side_effect_freq",
                    target_id=f"SideEffect::UMLS::{umls_id}",
                    target_type="SideEffect",
                    score=min(1.0, score),
                    source_db="SIDER",
                ))
        return rels


# ══════════════════════════════════════════════════════════════════════════
# STRING ADAPTER
# ══════════════════════════════════════════════════════════════════════════


class STRINGAdapter(DatasetAdapter):
    """
    STRING database adapter (protein-protein interactions).
    Public REST API + bulk downloads: https://string-db.org/

    Downloads protein links for Homo sapiens (taxon 9606).
    Score threshold: 700/1000 (high confidence).
    """

    NAME = "STRING"
    BASE_URL = "https://string-db.org"
    TAXON = 9606  # Homo sapiens
    SCORE_THRESHOLD = 700  # 0–1000; 700 = high confidence
    MAX_PROTEINS = 2000    # Limit for API calls

    def load(self) -> List[BiomedicalRelationship]:
        rels: List[BiomedicalRelationship] = []
        links_file = self.raw_dir / f"string_{self.TAXON}_links.txt.gz"

        # Try bulk download first (more complete)
        bulk_url = (
            f"https://stringdb-downloads.org/download/protein.links.v12.0/"
            f"{self.TAXON}.protein.links.v12.0.txt.gz"
        )
        try:
            self._download(bulk_url, links_file, "STRING PPI links (9606)")
            rels = self._parse_links_file(links_file)
        except Exception as e:
            logger.warning(f"[STRING] Bulk download failed ({e}). Using REST API fallback.")
            rels = self._load_via_api()

        clean, _ = self.validate(rels)
        return clean

    def _parse_links_file(self, path: Path) -> List[BiomedicalRelationship]:
        if not path.exists():
            return []

        use_full = bool(cfg.get("data", {}).get("drkg", {}).get("use_full", False))
        max_records = None if use_full else int(cfg.get("data", {}).get("drkg", {}).get("curated_size", 50000)) // 5

        rels = []
        opener = gzip.open if path.suffix == ".gz" else open

        try:
            with opener(path, "rt", encoding="utf-8", errors="ignore") as f:
                next(f, None)  # skip header
                for line in tqdm(f, desc="STRING PPI", mininterval=2.0):
                    parts = line.strip().split()
                    if len(parts) < 3:
                        continue
                    p1, p2, score = parts[0], parts[1], parts[2]
                    try:
                        score_int = int(score)
                    except ValueError:
                        continue
                    if score_int < self.SCORE_THRESHOLD:
                        continue

                    # STRING IDs: 9606.ENSP00000...
                    gene1 = f"Gene::ENSEMBL::{p1}"
                    gene2 = f"Gene::ENSEMBL::{p2}"

                    rels.append(BiomedicalRelationship(
                        source_id=gene1,
                        source_type="Gene",
                        relation="interacts_with",
                        target_id=gene2,
                        target_type="Gene",
                        score=self._normalize_score(score_int, 0.0, 1000.0),
                        source_db="STRING",
                    ))
                    if max_records is not None and len(rels) >= max_records:
                        logger.info(f"[STRING] Reached curated limit ({max_records:,}); set data.drkg.use_full=true for full file.")
                        break
        except (EOFError, OSError) as e:
            logger.warning(f"[STRING] Stopped reading {path.name} early ({e}); kept {len(rels):,} parsed relationships.")

        logger.info(f"[STRING] Loaded {len(rels):,} PPI relationships (score≥{self.SCORE_THRESHOLD})")
        return rels

    def _load_via_api(self) -> List[BiomedicalRelationship]:
        """Fetch interactions for a seed list of key proteins via REST API."""
        seed_proteins = [
            "TP53", "EGFR", "KRAS", "BRCA1", "BRCA2", "AKT1", "MTOR",
            "PTEN", "MYC", "BCL2", "TNF", "IL6", "IL10", "TGFB1",
            "APP", "BACE1", "MAPT", "SNCA", "LRRK2", "PINK1",
            "INSR", "IRS1", "SLC2A4", "PRKAA1",
        ]
        rels = []
        for protein in tqdm(seed_proteins, desc="STRING API"):
            try:
                url = (
                    f"{self.BASE_URL}/api/json/interaction_partners"
                    f"?identifier={protein}&species={self.TAXON}"
                    f"&limit=20&required_score={self.SCORE_THRESHOLD}"
                )
                resp = requests.get(url, timeout=30)
                if resp.status_code != 200:
                    continue
                data = resp.json()
                for item in data:
                    partner_name = item.get("preferredName_B", "")
                    score = item.get("score", 0) * 1000  # STRING returns 0–1
                    if not partner_name or score < self.SCORE_THRESHOLD:
                        continue
                    rels.append(BiomedicalRelationship(
                        source_id=f"Gene::SYMBOL::{protein}",
                        source_type="Gene",
                        relation="interacts_with",
                        target_id=f"Gene::SYMBOL::{partner_name}",
                        target_type="Gene",
                        score=self._normalize_score(score, 0, 1000),
                        source_db="STRING",
                    ))
                time.sleep(0.5)
            except Exception as e:
                logger.debug(f"[STRING] API error for {protein}: {e}")

        logger.info(f"[STRING] API: loaded {len(rels):,} PPI relationships")
        return rels


# ══════════════════════════════════════════════════════════════════════════
# CTD ADAPTER (Comparative Toxicogenomics Database)
# ══════════════════════════════════════════════════════════════════════════


class CTDAdapter(DatasetAdapter):
    """
    CTD (Comparative Toxicogenomics Database) adapter.
    Public downloads: https://ctdbase.org/downloads/

    Files:
      - CTD_chemicals_diseases.tsv.gz  — Chemical-Disease associations
      - CTD_genes_diseases.tsv.gz      — Gene-Disease associations
      - CTD_chem_gene_ixns.tsv.gz      — Chemical-Gene interactions
    """

    NAME = "CTD"

    CHEM_DISEASE_URL = "https://ctdbase.org/reports/CTD_chemicals_diseases.tsv.gz"
    GENE_DISEASE_URL = "https://ctdbase.org/reports/CTD_genes_diseases.tsv.gz"
    CHEM_GENE_URL = "https://ctdbase.org/reports/CTD_chem_gene_ixns.tsv.gz"

    def load(self) -> List[BiomedicalRelationship]:
        rels: List[BiomedicalRelationship] = []

        files = [
            (self.CHEM_DISEASE_URL, "ctd_chem_disease.tsv.gz",
             self._parse_chem_disease),
            (self.GENE_DISEASE_URL, "ctd_gene_disease.tsv.gz",
             self._parse_gene_disease),
            (self.CHEM_GENE_URL, "ctd_chem_gene.tsv.gz",
             self._parse_chem_gene),
        ]

        for url, filename, parser in files:
            dest = self.raw_dir / filename
            try:
                self._download(url, dest, f"CTD {filename}")
                rels.extend(parser(dest))
            except Exception as e:
                logger.warning(f"[CTD] Could not load {filename}: {e}")

        clean, _ = self.validate(rels)
        return clean

    def _parse_ctd_tsv(self, path: Path, min_cols: int = 5) -> Iterator[List[str]]:
        """Generic CTD TSV parser (skips comment lines, tolerates truncated gzip)."""
        opener = gzip.open if path.suffix == ".gz" else open
        try:
            with opener(path, "rt", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if line.startswith("#"):
                        continue
                    parts = line.strip().split("\t")
                    if len(parts) >= min_cols:
                        yield parts
        except (EOFError, OSError) as e:
            logger.warning(f"[CTD] Stopped reading {path.name} early ({e}).")

    def _parse_chem_disease(self, path: Path) -> List[BiomedicalRelationship]:
        """
        Columns:
          ChemicalName, ChemicalID (MESH), CasRN, DiseaseName, DiseaseID (MESH),
          DirectEvidence, InferenceGeneSymbol, InferenceScore, OmimIDs, PubMedIDs
        """
        use_full = bool(cfg.get("data", {}).get("drkg", {}).get("use_full", False))
        max_records = None if use_full else int(cfg.get("data", {}).get("drkg", {}).get("curated_size", 50000)) // 5

        rels = []
        relation_map = {
            "therapeutic": "treats",
            "marker/mechanism": "associated_with",
            "": "associated_with",
        }

        for parts in tqdm(self._parse_ctd_tsv(path, min_cols=6),
                          desc="CTD Chem-Disease"):
            chem_name, chem_mesh = parts[0], parts[1]
            disease_name, disease_mesh = parts[3], parts[4]
            direct_evidence = parts[5].strip().lower() if len(parts) > 5 else ""
            inference_score = parts[7] if len(parts) > 7 else "0"
            pmids = parts[9].split("|") if len(parts) > 9 else []

            if max_records is not None and not direct_evidence and len(rels) >= max_records // 2:
                continue

            try:
                score = float(inference_score) if inference_score else 1.0
                score = min(1.0, score / 100.0)  # CTD uses 0-100
            except ValueError:
                score = 0.5 if direct_evidence else 0.3

            relation = relation_map.get(direct_evidence, "associated_with")

            rels.append(BiomedicalRelationship(
                source_id=f"Compound::MESH::{chem_mesh}",
                source_type="Drug",
                relation=relation,
                target_id=f"Disease::MESH::{disease_mesh}",
                target_type="Disease",
                score=score,
                source_db="CTD",
                pmids=pmids[:5],
                extra={"chemical_name": chem_name, "disease_name": disease_name,
                       "direct_evidence": direct_evidence},
            ))
            if max_records is not None and len(rels) >= max_records:
                logger.info(f"[CTD] Chem-Disease reached curated limit ({max_records:,}).")
                break

        logger.info(f"[CTD] Chem-Disease: {len(rels):,} relationships")
        return rels

    def _parse_gene_disease(self, path: Path) -> List[BiomedicalRelationship]:
        """
        Columns:
          GeneSymbol, GeneID (NCBI), DiseaseName, DiseaseID, DirectEvidence,
          InferenceChemicalName, InferenceScore, OmimIDs, PubMedIDs
        """
        use_full = bool(cfg.get("data", {}).get("drkg", {}).get("use_full", False))
        max_records = None if use_full else int(cfg.get("data", {}).get("drkg", {}).get("curated_size", 50000)) // 5

        rels = []
        for parts in tqdm(self._parse_ctd_tsv(path, min_cols=5),
                          desc="CTD Gene-Disease"):
            gene_symbol, gene_ncbi = parts[0], parts[1]
            disease_name, disease_mesh = parts[2], parts[3]
            direct_evidence = parts[4].strip().lower() if len(parts) > 4 else ""

            if max_records is not None and not direct_evidence and len(rels) >= max_records // 2:
                continue

            try:
                score = float(parts[6]) / 100.0 if len(parts) > 6 and parts[6] else 0.5
            except ValueError:
                score = 0.5

            rels.append(BiomedicalRelationship(
                source_id=f"Gene::NCBI::{gene_ncbi}",
                source_type="Gene",
                relation="associated_with",
                target_id=f"Disease::MESH::{disease_mesh}",
                target_type="Disease",
                score=min(1.0, score),
                source_db="CTD",
                extra={"gene_symbol": gene_symbol, "disease_name": disease_name},
            ))
            if max_records is not None and len(rels) >= max_records:
                logger.info(f"[CTD] Gene-Disease reached curated limit ({max_records:,}).")
                break

        logger.info(f"[CTD] Gene-Disease: {len(rels):,} relationships")
        return rels

    def _parse_chem_gene(self, path: Path) -> List[BiomedicalRelationship]:
        """
        Columns:
          ChemicalName, ChemicalID (MESH), CasRN, GeneSymbol, GeneID (NCBI),
          GeneForms, Organism, OrganismID, Interaction, InteractionActions, PubMedIDs
        """
        use_full = bool(cfg.get("data", {}).get("drkg", {}).get("use_full", False))
        max_records = None if use_full else int(cfg.get("data", {}).get("drkg", {}).get("curated_size", 50000)) // 5

        rels = []
        action_map = {
            "increases expression": "upregulates",
            "decreases expression": "downregulates",
            "increases activity": "activates",
            "decreases activity": "inhibits",
            "binds": "binds",
            "increases phosphorylation": "activates",
            "decreases phosphorylation": "inhibits",
        }

        for parts in tqdm(self._parse_ctd_tsv(path, min_cols=9),
                          desc="CTD Chem-Gene"):
            chem_mesh = parts[1]
            gene_ncbi = parts[4]
            organism_id = parts[7]
            interaction_actions = parts[9] if len(parts) > 9 else ""

            # Only human interactions
            if organism_id and organism_id != "9606":
                continue

            relation = "interacts_with"
            for action_key, rel in action_map.items():
                if action_key in interaction_actions.lower():
                    relation = rel
                    break

            rels.append(BiomedicalRelationship(
                source_id=f"Compound::MESH::{chem_mesh}",
                source_type="Drug",
                relation=relation,
                target_id=f"Gene::NCBI::{gene_ncbi}",
                target_type="Gene",
                score=1.0,
                source_db="CTD",
                extra={"interaction_actions": interaction_actions},
            ))
            if max_records is not None and len(rels) >= max_records:
                logger.info(f"[CTD] Chem-Gene reached curated limit ({max_records:,}).")
                break

        logger.info(f"[CTD] Chem-Gene: {len(rels):,} relationships")
        return rels


# ══════════════════════════════════════════════════════════════════════════
# GTEx ADAPTER
# ══════════════════════════════════════════════════════════════════════════


class GTExAdapter(DatasetAdapter):
    """
    GTEx (Genotype-Tissue Expression) adapter.
    Public REST API: https://gtexportal.org/api/v2/

    Fetches top eQTL gene-tissue expression associations.
    """

    NAME = "GTEx"
    BASE_URL = "https://gtexportal.org/api/v2"

    # Key disease-relevant tissues
    TISSUES = [
        "Brain_Hippocampus",
        "Brain_Frontal_Cortex_BA9",
        "Brain_Caudate_basal_ganglia",
        "Liver",
        "Whole_Blood",
        "Adipose_Subcutaneous",
        "Heart_Left_Ventricle",
        "Lung",
        "Kidney_Cortex",
        "Colon_Sigmoid",
    ]

    # Key genes to query (disease-relevant seed list)
    SEED_GENES = [
        "APP", "PSEN1", "BACE1", "MAPT", "APOE",
        "SNCA", "LRRK2", "PINK1",
        "INSR", "PRKAA1", "FOXO1",
        "BRCA1", "EGFR", "TP53", "KRAS",
        "TNF", "IL6", "TGFB1",
        "ACE", "AGT",
    ]

    def load(self) -> List[BiomedicalRelationship]:
        rels: List[BiomedicalRelationship] = []

        for gene in tqdm(self.SEED_GENES, desc="GTEx genes"):
            for tissue in self.TISSUES[:3]:  # limit API calls
                try:
                    tissue_rels = self._fetch_gene_expression(gene, tissue)
                    rels.extend(tissue_rels)
                    time.sleep(0.2)
                except Exception as e:
                    logger.debug(f"[GTEx] {gene}/{tissue}: {e}")

        clean, _ = self.validate(rels)
        return clean

    def _fetch_gene_expression(self, gene: str, tissue: str) -> List[BiomedicalRelationship]:
        url = f"{self.BASE_URL}/expression/geneExpression"
        params = {"gencodeId": gene, "tissueSiteDetailId": tissue}

        try:
            resp = requests.get(url, params=params, timeout=20)
            if resp.status_code != 200:
                return []
            data = resp.json()
            gene_expression = data.get("geneExpression", [])
        except Exception:
            return []

        rels = []
        for item in gene_expression[:5]:
            median = item.get("median", 0)
            gene_id = item.get("gencodeId", gene)
            # Normalize TPM to 0–1 (cap at 100 TPM)
            score = min(1.0, median / 100.0)

            rels.append(BiomedicalRelationship(
                source_id=f"Gene::ENSEMBL::{gene_id}",
                source_type="Gene",
                relation="expressed_in",
                target_id=f"Tissue::GTEX::{tissue}",
                target_type="Tissue",
                score=score,
                source_db="GTEx",
                extra={"tissue": tissue, "median_tpm": median},
            ))

        return rels


# ══════════════════════════════════════════════════════════════════════════
# HUMAN PROTEIN ATLAS ADAPTER
# ══════════════════════════════════════════════════════════════════════════


class HumanProteinAtlasAdapter(DatasetAdapter):
    """
    Human Protein Atlas adapter.
    Public REST API: https://www.proteinatlas.org/api/

    Fetches protein-tissue expression and cancer expression data.
    """

    NAME = "HPA"
    BASE_URL = "https://www.proteinatlas.org"

    EXPRESSION_URL = "https://www.proteinatlas.org/api/search_download.php"

    def load(self) -> List[BiomedicalRelationship]:
        rels: List[BiomedicalRelationship] = []

        # Download normal tissue expression
        tissue_file = self.raw_dir / "hpa_normal_tissue.tsv.gz"
        try:
            url = f"{self.BASE_URL}/download/normal_tissue.tsv.zip"
            self._download(url, self.raw_dir / "hpa_normal_tissue.zip",
                           "HPA Normal Tissue")
            # Extract if needed
        except Exception as e:
            logger.warning(f"[HPA] Download failed: {e}. Using API fallback.")
            rels.extend(self._load_via_api())

        if tissue_file.exists():
            rels.extend(self._parse_tissue_expression(tissue_file))

        clean, _ = self.validate(rels)
        return clean

    def _load_via_api(self) -> List[BiomedicalRelationship]:
        """Load protein expression for key genes via HPA search API."""
        seed_genes = [
            "APP", "BACE1", "PSEN1", "TP53", "EGFR", "BRCA1",
            "MYC", "KRAS", "AKT1", "MTOR", "IL6", "TNF",
        ]
        rels = []
        for gene in tqdm(seed_genes, desc="HPA API"):
            try:
                url = f"{self.BASE_URL}/{gene}.json"
                resp = requests.get(url, timeout=20)
                if resp.status_code != 200:
                    continue
                data = resp.json()
                # Parse tissue expression entries
                tissue_expression = data.get("tissue_expression", [])
                for entry in tissue_expression[:10]:
                    tissue = entry.get("tissue", "")
                    level = entry.get("level", "").lower()
                    level_map = {"high": 1.0, "medium": 0.67, "low": 0.33, "not detected": 0.0}
                    score = level_map.get(level, 0.5)
                    if score == 0.0:
                        continue

                    rels.append(BiomedicalRelationship(
                        source_id=f"Gene::SYMBOL::{gene}",
                        source_type="Gene",
                        relation="expressed_in",
                        target_id=f"Tissue::HPA::{tissue.replace(' ', '_')}",
                        target_type="Tissue",
                        score=score,
                        source_db="HPA",
                        extra={"expression_level": level},
                    ))
                time.sleep(0.3)
            except Exception as e:
                logger.debug(f"[HPA] Error for {gene}: {e}")

        logger.info(f"[HPA] API loaded {len(rels):,} gene-tissue relationships")
        return rels

    def _parse_tissue_expression(self, path: Path) -> List[BiomedicalRelationship]:
        """Parse downloaded normal_tissue.tsv file."""
        rels = []
        opener = gzip.open if str(path).endswith(".gz") else open
        try:
            with opener(path, "rt", encoding="utf-8") as f:
                reader = csv.DictReader(f, delimiter="\t")
                for row in tqdm(reader, desc="HPA tissue"):
                    gene = row.get("Gene name", "")
                    tissue = row.get("Tissue", "")
                    level = row.get("Level", "").lower()
                    level_map = {"high": 1.0, "medium": 0.67, "low": 0.33, "not detected": 0.0}
                    score = level_map.get(level, 0.0)
                    if score == 0.0 or not gene or not tissue:
                        continue

                    rels.append(BiomedicalRelationship(
                        source_id=f"Gene::SYMBOL::{gene}",
                        source_type="Gene",
                        relation="expressed_in",
                        target_id=f"Tissue::HPA::{tissue.replace(' ', '_')}",
                        target_type="Tissue",
                        score=score,
                        source_db="HPA",
                    ))
        except Exception as e:
            logger.error(f"[HPA] Parse error: {e}")
        return rels


# ══════════════════════════════════════════════════════════════════════════
# PUBMED ADAPTER
# ══════════════════════════════════════════════════════════════════════════


class PubMedAdapter(DatasetAdapter):
    """
    PubMed adapter using Biopython Entrez.
    Fetches abstracts for drug-disease/gene-disease query pairs.
    Relationships extracted from metadata (not LLM) — publication evidence.
    """

    NAME = "PubMed"

    def __init__(self, raw_dir: Path, processed_dir: Path,
                 email: str = "researcher@example.com",
                 api_key: str = ""):
        super().__init__(raw_dir, processed_dir)
        self.email = email
        self.api_key = api_key
        self._configure_entrez()

    def _configure_entrez(self) -> None:
        try:
            from Bio import Entrez
            Entrez.email = self.email
            if self.api_key:
                Entrez.api_key = self.api_key
        except ImportError:
            logger.warning("[PubMed] Biopython not installed. PubMed adapter disabled.")

    def load(self) -> List[BiomedicalRelationship]:
        """Load publication evidence for drug-disease pairs."""
        query_pairs = [
            ("Alzheimer's disease", ["Metformin", "Simvastatin", "Aspirin"]),
            ("Parkinson's disease", ["Metformin", "Aspirin", "Selegiline"]),
            ("Type 2 Diabetes", ["Metformin", "Dapagliflozin", "Sitagliptin"]),
            ("Breast Cancer", ["Tamoxifen", "Paclitaxel", "Simvastatin"]),
            ("Lung Cancer", ["Erlotinib", "Paclitaxel", "Metformin"]),
        ]

        rels = []
        for disease, drugs in query_pairs:
            for drug in drugs:
                try:
                    pmids, year = self._search_pubmed(drug, disease)
                    if pmids:
                        rels.append(BiomedicalRelationship(
                            source_id=f"Compound::NAME::{drug.replace(' ', '_')}",
                            source_type="Drug",
                            relation="has_pubmed_evidence",
                            target_id=f"Disease::NAME::{disease.replace(' ', '_')}",
                            target_type="Disease",
                            score=min(1.0, len(pmids) / 50.0),
                            publication_year=year,
                            source_db="PubMed",
                            pmids=pmids[:10],
                        ))
                except Exception as e:
                    logger.debug(f"[PubMed] {drug}/{disease}: {e}")
                time.sleep(0.35)

        clean, _ = self.validate(rels)
        return clean

    def _search_pubmed(self, drug: str, disease: str,
                       max_results: int = 20) -> Tuple[List[str], Optional[int]]:
        """Search PubMed and return (pmid_list, most_recent_year)."""
        try:
            from Bio import Entrez
        except ImportError:
            return [], None

        query = f'"{drug}"[Title/Abstract] AND "{disease}"[Title/Abstract]'
        handle = Entrez.esearch(db="pubmed", term=query, retmax=max_results, sort="relevance")
        record = Entrez.read(handle)
        handle.close()

        pmids = record.get("IdList", [])
        if not pmids:
            return [], None

        # Get most recent year
        try:
            handle = Entrez.efetch(db="pubmed", id=pmids[0], rettype="xml", retmode="xml")
            records = Entrez.read(handle)
            handle.close()
            articles = records.get("PubmedArticle", [])
            if articles:
                pub_date = (
                    articles[0].get("MedlineCitation", {})
                    .get("Article", {})
                    .get("Journal", {})
                    .get("JournalIssue", {})
                    .get("PubDate", {})
                )
                year = int(pub_date.get("Year", 0)) or None
            else:
                year = None
        except Exception:
            year = None

        return pmids, year


# ══════════════════════════════════════════════════════════════════════════
# CLINICAL TRIALS ADAPTER
# ══════════════════════════════════════════════════════════════════════════


class ClinicalTrialsAdapter(DatasetAdapter):
    """
    ClinicalTrials.gov adapter.
    Public REST API v2: https://clinicaltrials.gov/api/v2/

    Fetches Phase 2/3 trials for drug-disease pairs.
    """

    NAME = "ClinicalTrials"
    BASE_URL = "https://clinicaltrials.gov/api/v2"

    PHASE_SCORE = {
        "PHASE1": 0.2,
        "PHASE2": 0.5,
        "PHASE3": 0.8,
        "PHASE4": 1.0,
    }

    # Condition-drug query pairs
    QUERIES = [
        ("Alzheimer Disease", ["Metformin", "Simvastatin"]),
        ("Parkinson Disease", ["Metformin", "Aspirin"]),
        ("Type 2 Diabetes", ["Dapagliflozin", "Sitagliptin"]),
        ("Breast Cancer", ["Tamoxifen", "Paclitaxel"]),
        ("Heart Failure", ["Lisinopril", "Bisoprolol"]),
    ]

    def load(self) -> List[BiomedicalRelationship]:
        rels = []
        for condition, interventions in self.QUERIES:
            for drug in interventions:
                try:
                    batch = self._fetch_trials(condition, drug)
                    rels.extend(batch)
                    time.sleep(0.5)
                except Exception as e:
                    logger.debug(f"[ClinicalTrials] {drug}/{condition}: {e}")

        clean, _ = self.validate(rels)
        return clean

    def _fetch_trials(self, condition: str, intervention: str) -> List[BiomedicalRelationship]:
        url = f"{self.BASE_URL}/studies"
        params = {
            "query.cond": condition,
            "query.intr": intervention,
            "filter.phase": "PHASE2,PHASE3,PHASE4",
            "pageSize": 20,
            "format": "json",
        }

        resp = requests.get(url, params=params, timeout=30)
        if resp.status_code != 200:
            return []

        data = resp.json()
        studies = data.get("studies", [])
        rels = []

        for study in studies:
            proto = study.get("protocolSection", {})
            id_module = proto.get("identificationModule", {})
            status_module = proto.get("statusModule", {})
            design_module = proto.get("designModule", {})

            nct_id = id_module.get("nctId", "")
            status = status_module.get("overallStatus", "")
            phases = design_module.get("phases", [])
            phase = phases[0] if phases else "UNKNOWN"

            start_date = status_module.get("startDateStruct", {})
            year_str = start_date.get("date", "")
            try:
                year = int(year_str[:4]) if year_str else None
            except ValueError:
                year = None

            score = self.PHASE_SCORE.get(phase, 0.3)

            rels.append(BiomedicalRelationship(
                source_id=f"Compound::NAME::{intervention.replace(' ', '_')}",
                source_type="Drug",
                relation="in_clinical_trial_for",
                target_id=f"Disease::NAME::{condition.replace(' ', '_')}",
                target_type="Disease",
                score=score,
                publication_year=year,
                source_db="ClinicalTrials",
                extra={
                    "nct_id": nct_id,
                    "status": status,
                    "phase": phase,
                },
            ))

        return rels


# ══════════════════════════════════════════════════════════════════════════
# ORCHESTRATOR: DataLoader
# ══════════════════════════════════════════════════════════════════════════


class DataLoader:
    """
    Orchestrates all dataset adapters.
    Loads enabled sources, validates relationships, deduplicates,
    and writes to data/processed/relationships.tsv.
    """

    def __init__(
        self,
        raw_dir: Optional[Path] = None,
        processed_dir: Optional[Path] = None,
        enabled_sources: Optional[List[str]] = None,
    ):
        self.raw_dir = raw_dir or Path(settings.raw_data_dir)
        self.processed_dir = processed_dir or Path(settings.processed_data_dir)
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)

        self.enabled_sources = enabled_sources or [
            "DrugBank", "SIDER", "STRING", "CTD", "GTEx", "HPA", "PubMed", "ClinicalTrials"
        ]

        self._adapters: Dict[str, DatasetAdapter] = {
            "DrugBank": DrugBankAdapter(self.raw_dir, self.processed_dir),
            "SIDER": SIDERAdapter(self.raw_dir, self.processed_dir),
            "STRING": STRINGAdapter(self.raw_dir, self.processed_dir),
            "CTD": CTDAdapter(self.raw_dir, self.processed_dir),
            "GTEx": GTExAdapter(self.raw_dir, self.processed_dir),
            "HPA": HumanProteinAtlasAdapter(self.raw_dir, self.processed_dir),
            "PubMed": PubMedAdapter(
                self.raw_dir, self.processed_dir,
                email=settings.ncbi_email,
                api_key=settings.ncbi_api_key,
            ),
            "ClinicalTrials": ClinicalTrialsAdapter(self.raw_dir, self.processed_dir),
        }

    # ------------------------------------------------------------------
    def load_all(self, sources: Optional[List[str]] = None) -> List[BiomedicalRelationship]:
        """Load all enabled data sources and return merged relationships."""
        all_rels: List[BiomedicalRelationship] = []
        global_report = ValidationReport()
        target_sources = sources if sources is not None else self.enabled_sources

        for source_name in target_sources:
            if source_name not in self._adapters:
                logger.warning(f"Unknown source: {source_name}")
                continue

            adapter = self._adapters[source_name]
            logger.info(f"Loading {source_name} …")
            try:
                rels = adapter.load()
                all_rels.extend(rels)
                global_report.total += len(rels)
                global_report.valid += len(rels)
            except Exception as exc:
                logger.error(f"[{source_name}] Load failed: {exc}")
                global_report.warnings.append(f"{source_name}: {exc}")

        # Global deduplication
        before_dedup = len(all_rels)
        seen = set()
        deduped = []
        for rel in all_rels:
            key = rel.triple_key()
            if key not in seen:
                seen.add(key)
                deduped.append(rel)

        global_report.duplicates_removed = before_dedup - len(deduped)
        logger.info(
            f"Total relationships: {before_dedup:,} → "
            f"after dedup: {len(deduped):,} "
            f"(removed {global_report.duplicates_removed:,} duplicates)"
        )

        # Persist
        self._save_relationships(deduped)
        return deduped

    def load_source(self, source_name: str) -> List[BiomedicalRelationship]:
        """Load a single data source by name."""
        if source_name not in self._adapters:
            raise ValueError(f"Unknown source: {source_name}. "
                             f"Available: {list(self._adapters.keys())}")
        return self._adapters[source_name].load()

    # ------------------------------------------------------------------
    def _save_relationships(self, rels: List[BiomedicalRelationship]) -> None:
        """Write all relationships to TSV."""
        out = self.processed_dir / "relationships.tsv"
        with open(out, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "source_id", "source_type", "relation",
                    "target_id", "target_type", "score",
                    "publication_year", "source_db",
                ],
                delimiter="\t",
            )
            writer.writeheader()
            for rel in rels:
                writer.writerow(rel.to_dict())
        logger.success(f"Saved {len(rels):,} relationships → {out}")

    def quality_report(self, rels: List[BiomedicalRelationship]) -> Dict[str, Any]:
        """Generate a data quality report."""
        from collections import Counter

        source_counts = Counter(r.source_db for r in rels)
        type_counts = Counter((r.source_type, r.target_type) for r in rels)
        relation_counts = Counter(r.relation for r in rels)

        # Orphan detection: entities that only appear once (isolated)
        entity_degree: Dict[str, int] = {}
        for rel in rels:
            entity_degree[rel.source_id] = entity_degree.get(rel.source_id, 0) + 1
            entity_degree[rel.target_id] = entity_degree.get(rel.target_id, 0) + 1

        orphans = [e for e, d in entity_degree.items() if d == 1]

        report = {
            "total_relationships": len(rels),
            "unique_entities": len(entity_degree),
            "orphan_nodes": len(orphans),
            "by_source": dict(source_counts),
            "by_entity_pair": {f"{s}->{t}": c for (s, t), c in type_counts.most_common(10)},
            "top_relations": dict(relation_counts.most_common(10)),
        }

        logger.info(f"Quality report: {json.dumps(report, indent=2)}")
        return report


def run_data_ingestion(sources: Optional[List[str]] = None) -> List[BiomedicalRelationship]:
    """
    Convenience entry-point to execute the complete data ingestion pipeline across all configured sources.
    """
    loader = DataLoader()
    rels = loader.load_all(sources=sources)
    loader.quality_report(rels)
    return rels


if __name__ == "__main__":
    run_data_ingestion()
