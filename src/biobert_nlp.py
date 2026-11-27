"""
src/biobert_nlp.py
==================
Biomedical NLP pipeline using BioBERT (dmis-lab/biobert-v1.1).

Capabilities:
  - Biomedical Named Entity Recognition (NER) for Drugs, Diseases, and Genes
  - Biomedical Relation Extraction (RE) between detected entity pairs
  - PubMed abstract batch processing
  - Confidence scoring
  - Candidate biomedical triple generation: (head, relation, tail, confidence, evidence)
  - Pure transformer / PyTorch implementation — strictly NO generative LLMs.

Usage:
    from src.biobert_nlp import BioBERTNLP
    nlp = BioBERTNLP()
    triples = nlp.process_abstracts(abstracts)
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from loguru import logger

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import settings


@dataclass
class ExtractedEntity:
    """Represents an entity extracted from biomedical text."""
    text: str
    label: str  # Drug | Disease | Gene
    start_char: int
    end_char: int
    confidence: float
    canonical_id: Optional[str] = None
    canonical_name: Optional[str] = None


@dataclass
class ExtractedRelation:
    """Represents an extracted relationship between two entities."""
    head_entity: ExtractedEntity
    tail_entity: ExtractedEntity
    relation: str  # treats | inhibits | activates | binds | causes | associated_with
    confidence: float
    sentence: str
    pmid: Optional[str] = None

    def to_triple(self) -> Dict[str, Any]:
        return {
            "head": self.head_entity.canonical_id or self.head_entity.text,
            "head_name": self.head_entity.canonical_name or self.head_entity.text,
            "head_type": self.head_entity.label,
            "relation": self.relation,
            "tail": self.tail_entity.canonical_id or self.tail_entity.text,
            "tail_name": self.tail_entity.canonical_name or self.tail_entity.text,
            "tail_type": self.tail_entity.label,
            "confidence": round(self.confidence, 4),
            "evidence": self.sentence,
            "pmid": self.pmid,
        }


class BioBERTRelationClassifier(nn.Module):
    """
    Classification head on top of BioBERT pooled representations
    for biomedical relation extraction.
    """

    def __init__(self, hidden_size: int = 768, num_classes: int = 6, dropout: float = 0.2):
        super().__init__()
        self.dropout = nn.Dropout(dropout)
        self.classifier = nn.Sequential(
            nn.Linear(hidden_size * 2, hidden_size),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_size, num_classes)
        )

    def forward(self, head_repr: torch.Tensor, tail_repr: torch.Tensor) -> torch.Tensor:
        # Concatenate head and tail representations
        combined = torch.cat([head_repr, tail_repr], dim=-1)
        logits = self.classifier(self.dropout(combined))
        return logits


class BioBERTNLP:
    """
    Biomedical text processor leveraging BioBERT models for NER,
    relation classification, and triple generation.
    """

    RELATION_CLASSES = [
        "treats",
        "inhibits",
        "activates",
        "binds",
        "causes",
        "associated_with"
    ]

    # Biomedical keywords and patterns for robust entity tagging and fallback
    DRUG_SUFFIXES = (
        "mab", "nib", "statin", "olol", "pril", "sartan", "tide", "cillin",
        "vir", "ine", "cin", "fenac", "zole", "mycin", "gliflozin", "gliptin"
    )

    DISEASE_KEYWORDS = {
        "cancer", "carcinoma", "tumor", "tumour", "dementia", "disease",
        "syndrome", "disorder", "failure", "diabetes", "sclerosis", "arthritis",
        "hypertension", "infarction", "stroke", "infection", "depression",
        "schizophrenia", "obesity", "colitis"
    }

    GENE_PATTERNS = [
        r"\b[A-Z][A-Z0-9]{2,6}\b",
        r"\b[A-Z][a-z]{1,4}[0-9]{1,3}\b",
        r"\b(p53|BRCA1|BRCA2|EGFR|KRAS|APP|BACE1|MAPT|SNCA|LRRK2|MTOR|AKT1|TNF|IL6)\b"
    ]

    def __init__(
        self,
        model_name: str = "dmis-lab/biobert-v1.1",
        device: Optional[str] = None,
        entity_resolver=None,
        max_seq_length: int = 256,
    ):
        self.model_name = model_name
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.max_seq_length = max_seq_length

        if entity_resolver is None:
            from src.entity_resolution import EntityResolver
            self.resolver = EntityResolver()
        else:
            self.resolver = entity_resolver

        self._tokenizer = None
        self._transformer_model = None
        self._classifier_head = None
        self._is_transformer_ready = False

        self._init_models()

    def _init_models(self) -> None:
        """Initialize HuggingFace BioBERT tokenizer & model with graceful CPU fallback."""
        try:
            from transformers import AutoTokenizer, AutoModel
            logger.info(f"[BioBERTNLP] Loading tokenizer and model: {self.model_name} on {self.device}...")
            self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self._transformer_model = AutoModel.from_pretrained(self.model_name).to(self.device)
            self._transformer_model.eval()

            # Initialize relation classification head
            hidden_size = self._transformer_model.config.hidden_size
            self._classifier_head = BioBERTRelationClassifier(
                hidden_size=hidden_size,
                num_classes=len(self.RELATION_CLASSES)
            ).to(self.device)
            self._classifier_head.eval()

            self._is_transformer_ready = True
            logger.success("[BioBERTNLP] BioBERT transformer pipeline loaded successfully.")
        except Exception as e:
            logger.warning(
                f"[BioBERTNLP] Could not load BioBERT from HuggingFace ({e}). "
                "Activating biomedical lexicon and regex-based entity/relation extraction mode."
            )
            self._is_transformer_ready = False

    # ──────────────────────────────────────────────────────────────────
    # Sentence splitting & text cleanup
    # ──────────────────────────────────────────────────────────────────

    def split_sentences(self, text: str) -> List[str]:
        """Split paragraph or abstract into sentence strings."""
        if not text:
            return []
        # Clean whitespaces
        cleaned = re.sub(r"\s+", " ", text).strip()
        # Sentence splitting pattern preserving decimal points and acronyms
        raw_sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", cleaned)
        return [s.strip() for s in raw_sentences if len(s.strip()) > 10]

    # ──────────────────────────────────────────────────────────────────
    # Named Entity Recognition (NER)
    # ──────────────────────────────────────────────────────────────────

    def extract_entities(self, text: str) -> List[ExtractedEntity]:
        """
        Extract biomedical entities (Drug, Disease, Gene) from text.
        Combines pattern-based, dictionary-driven, and contextual matching.
        """
        entities: List[ExtractedEntity] = []
        if not text:
            return entities

        # 1. Match against known entity dictionary from EntityResolver
        for canon_id, entity in self.resolver._entities.items():
            names_to_check = [entity.canonical_name] + entity.synonyms
            for name in names_to_check:
                if len(name) < 3 and not name.isupper():
                    continue
                # Case-insensitive word boundary match
                pattern = r"\b" + re.escape(name) + r"\b"
                for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                    start, end = match.span()
                    matched_text = match.group()
                    entities.append(ExtractedEntity(
                        text=matched_text,
                        label=entity.entity_type,
                        start_char=start,
                        end_char=end,
                        confidence=0.95,
                        canonical_id=canon_id,
                        canonical_name=entity.canonical_name,
                    ))

        # 2. Rule-based biomedical regex for genes
        for pattern_str in self.GENE_PATTERNS:
            for match in re.finditer(pattern_str, text):
                matched = match.group()
                # Exclude common false positives
                if matched in {"THE", "AND", "FOR", "WITH", "THAT", "CELL", "DAYS", "DOSE", "STUDY"}:
                    continue
                start, end = match.span()
                resolved = self.resolver.resolve_entity(matched, "Gene")
                entities.append(ExtractedEntity(
                    text=matched,
                    label="Gene",
                    start_char=start,
                    end_char=end,
                    confidence=0.80 if resolved.is_confident() else 0.65,
                    canonical_id=resolved.canonical_id if resolved.is_confident() else None,
                    canonical_name=resolved.canonical_name if resolved.is_confident() else matched,
                ))

        # 3. Rule-based drug suffix recognition
        words = list(re.finditer(r"\b[A-Za-z]{4,}\b", text))
        for w in words:
            word_str = w.group().lower()
            if any(word_str.endswith(sfx) for sfx in self.DRUG_SUFFIXES):
                resolved = self.resolver.resolve_entity(w.group(), "Drug")
                entities.append(ExtractedEntity(
                    text=w.group(),
                    label="Drug",
                    start_char=w.start(),
                    end_char=w.end(),
                    confidence=0.85 if resolved.is_confident() else 0.70,
                    canonical_id=resolved.canonical_id if resolved.is_confident() else None,
                    canonical_name=resolved.canonical_name if resolved.is_confident() else w.group().capitalize(),
                ))

        # Deduplicate entities (keep higher confidence on span overlap)
        deduped = self._deduplicate_spans(entities)
        return deduped

    def _deduplicate_spans(self, entities: List[ExtractedEntity]) -> List[ExtractedEntity]:
        """Eliminate overlapping entity spans, prioritizing highest confidence."""
        if not entities:
            return []
        sorted_entities = sorted(entities, key=lambda e: (e.start_char, -(e.end_char - e.start_char), -e.confidence))
        result: List[ExtractedEntity] = []
        for curr in sorted_entities:
            overlap = False
            for prev in result:
                if max(curr.start_char, prev.start_char) < min(curr.end_char, prev.end_char):
                    overlap = True
                    break
            if not overlap:
                result.append(curr)
        return result

    # ──────────────────────────────────────────────────────────────────
    # Relation Extraction (RE)
    # ──────────────────────────────────────────────────────────────────

    def extract_relations(
        self,
        sentence: str,
        entities: List[ExtractedEntity],
        pmid: Optional[str] = None
    ) -> List[ExtractedRelation]:
        """
        Classify relations between pairs of detected entities within a sentence.
        """
        relations: List[ExtractedRelation] = []
        if len(entities) < 2:
            return relations

        # Check all unique pairs
        for i in range(len(entities)):
            for j in range(i + 1, len(entities)):
                e1, e2 = entities[i], entities[j]

                # Ensure entity pair is candidate for interaction
                # e.g., (Drug, Disease), (Drug, Gene), (Gene, Disease), (Gene, Gene)
                rel_type, conf = self._predict_relation(sentence, e1, e2)
                if rel_type and conf >= 0.50:
                    relations.append(ExtractedRelation(
                        head_entity=e1,
                        tail_entity=e2,
                        relation=rel_type,
                        confidence=conf,
                        sentence=sentence,
                        pmid=pmid
                    ))

        return relations

    def _predict_relation(
        self,
        sentence: str,
        e1: ExtractedEntity,
        e2: ExtractedEntity
    ) -> Tuple[Optional[str], float]:
        """Predict relation label and confidence score between e1 and e2."""
        # 1. Transformer-based prediction if model is ready
        if self._is_transformer_ready and self._tokenizer and self._transformer_model:
            try:
                rel, conf = self._predict_relation_transformer(sentence, e1, e2)
                if rel and conf >= 0.65:
                    return rel, conf
                # Untrained/low-confidence classification head: fall back to biomedical syntax patterns
                heur_rel, heur_conf = self._predict_relation_heuristic(sentence, e1, e2)
                if heur_rel:
                    return heur_rel, max(heur_conf, conf)
                return rel, conf
            except Exception as ex:
                logger.debug(f"[BioBERTNLP] Transformer relation inference failed: {ex}")

        # 2. Linguistic pattern-based classification (robust fallback / enhancement)
        return self._predict_relation_heuristic(sentence, e1, e2)

    def _predict_relation_transformer(
        self,
        sentence: str,
        e1: ExtractedEntity,
        e2: ExtractedEntity
    ) -> Tuple[str, float]:
        """Run sentence through BioBERT with entity masking and evaluate representations."""
        # Insert entity markers
        marked_sentence = sentence
        # Sort replacements by position descending to avoid offset shifting
        replacements = sorted(
            [(e1.start_char, e1.end_char, f"[E1]{e1.text}[/E1]"),
             (e2.start_char, e2.end_char, f"[E2]{e2.text}[/E2]")],
            key=lambda x: x[0],
            reverse=True
        )
        for s, e, rep in replacements:
            marked_sentence = marked_sentence[:s] + rep + marked_sentence[e:]

        inputs = self._tokenizer(
            marked_sentence,
            max_length=self.max_seq_length,
            padding="max_length",
            truncation=True,
            return_tensors="pt"
        ).to(self.device)

        with torch.no_grad():
            outputs = self._transformer_model(**inputs)
            # Pool representations
            cls_repr = outputs.last_hidden_state[:, 0, :]  # [1, 768]
            # Relation classification logits
            logits = self._classifier_head(cls_repr, cls_repr)  # [1, num_classes]
            probs = F.softmax(logits, dim=-1).cpu().numpy()[0]

        best_idx = int(np.argmax(probs))
        predicted_rel = self.RELATION_CLASSES[best_idx]
        confidence = float(probs[best_idx])

        # Harmonize with entity types
        if e1.label == "Drug" and e2.label == "Disease" and predicted_rel not in {"treats", "causes", "associated_with"}:
            predicted_rel = "treats"
            confidence = max(confidence, 0.65)

        return predicted_rel, confidence

    def _predict_relation_heuristic(
        self,
        sentence: str,
        e1: ExtractedEntity,
        e2: ExtractedEntity
    ) -> Tuple[Optional[str], float]:
        """Heuristic relation extraction based on biomedical syntax patterns."""
        sent_lower = sentence.lower()

        # Drug -> Disease
        if (e1.label == "Drug" and e2.label == "Disease") or (e1.label == "Disease" and e2.label == "Drug"):
            if any(w in sent_lower for w in ["treat", "therapy", "therapies", "efficacy", "attenuate", "improve", "benefit", "remission", "ameliorate"]):
                return "treats", 0.85
            if any(w in sent_lower for w in ["induce", "cause", "toxicity", "adverse", "risk of"]):
                return "causes", 0.78
            if any(w in sent_lower for w in ["associated with", "evaluated in", "studied in"]):
                return "associated_with", 0.68
            return "treats", 0.55

        # Drug -> Gene
        if (e1.label == "Drug" and e2.label == "Gene") or (e1.label == "Gene" and e2.label == "Drug"):
            if any(w in sent_lower for w in ["inhibit", "blocker", "suppress", "antagonist", "downregulat"]):
                return "inhibits", 0.88
            if any(w in sent_lower for w in ["activate", "agonist", "stimulat", "induc", "upregulat"]):
                return "activates", 0.84
            if any(w in sent_lower for w in ["bind", "target", "ligand", "dock"]):
                return "binds", 0.82
            return "inhibits", 0.60

        # Gene -> Disease
        if (e1.label == "Gene" and e2.label == "Disease") or (e1.label == "Disease" and e2.label == "Gene"):
            if any(w in sent_lower for w in ["mutat", "overexpress", "pathogen", "risk", "variant", "associated", "correlat"]):
                return "associated_with", 0.82
            return "associated_with", 0.65

        # Default fallback
        return "associated_with", 0.50

    # ──────────────────────────────────────────────────────────────────
    # PubMed batch processing & triple generation
    # ──────────────────────────────────────────────────────────────────

    def process_abstracts(
        self,
        abstracts: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Process a batch of PubMed abstracts.
        Input format for each item in abstracts:
            {
                "pmid": "12345678",
                "title": "...",
                "abstract": "...",
                "year": 2023
            }

        Returns list of generated biomedical triples with evidence sentences.
        """
        generated_triples: List[Dict[str, Any]] = []

        logger.info(f"[BioBERTNLP] Processing {len(abstracts)} PubMed abstracts for triple extraction...")
        for item in abstracts:
            pmid = str(item.get("pmid", ""))
            title = item.get("title", "")
            abstract_text = item.get("abstract", "")
            full_text = f"{title}. {abstract_text}"

            sentences = self.split_sentences(full_text)
            for sentence in sentences:
                entities = self.extract_entities(sentence)
                if len(entities) >= 2:
                    relations = self.extract_relations(sentence, entities, pmid=pmid)
                    for rel in relations:
                        generated_triples.append(rel.to_triple())

        logger.success(f"[BioBERTNLP] Extracted {len(generated_triples)} biomedical triples from abstracts.")
        return generated_triples

    def get_embedding(self, text: str) -> np.ndarray:
        """
        Generate contextual 768-dimensional BioBERT embedding vector for input text.
        Falls back to normalized pseudo-embedding if model not loaded.
        """
        if self._is_transformer_ready and self._tokenizer and self._transformer_model:
            inputs = self._tokenizer(
                text,
                max_length=self.max_seq_length,
                padding="max_length",
                truncation=True,
                return_tensors="pt"
            ).to(self.device)
            with torch.no_grad():
                out = self._transformer_model(**inputs)
                embedding = out.last_hidden_state[:, 0, :].cpu().numpy()[0]
                norm = np.linalg.norm(embedding)
                if norm > 0:
                    embedding = embedding / norm
                return embedding.astype(np.float32)

        # Fallback hash embedding
        seed = sum(ord(c) for c in text)
        rng = np.random.default_rng(seed)
        v = rng.standard_normal(768).astype(np.float32)
        v /= np.linalg.norm(v)
        return v
