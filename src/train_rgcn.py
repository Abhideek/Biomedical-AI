"""
src/train_rgcn.py
=================
Trains Relational Graph Convolutional Network (RGCN) with a DistMult link-prediction decoder.

Architecture:
  - Encoder: 2-3 RGCN layers aggregating relational multi-hop neighborhoods
  - Supported node types: Drug, Disease, Gene, Tissue
  - Node Features: Pre-computed domain features from `data/processed/node_features.npz`
  - Decoder: DistMult relational scoring
  - Negative Sampling: 10 corrupted head/tail samples per positive triple
  - Optimization: Adam with early stopping, learning rate scheduling, and TensorBoard logging
  - Output: `data/embeddings/rgcn_best.pt`

Usage:
    python -m src.train_rgcn --epochs 100 --hidden 128 --num-layers 2
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from loguru import logger
try:
    from torch.utils.tensorboard import SummaryWriter
except (ImportError, ModuleNotFoundError):
    class SummaryWriter:  # type: ignore
        """Fallback dummy SummaryWriter when tensorboard is not installed."""
        def __init__(self, *args, **kwargs):
            pass
        def add_scalar(self, *args, **kwargs):
            pass
        def close(self):
            pass

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import settings, cfg


def set_seed(seed: int = 42) -> None:
    import random
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


# ══════════════════════════════════════════════════════════════════════════
# RGCN MODEL DEFINITION
# ══════════════════════════════════════════════════════════════════════════

class RGCNLayer(nn.Module):
    """
    Single Relational Graph Convolution Layer.
    Uses basis-decomposition or block-diagonal decomposition for relation weights.
    """

    def __init__(
        self,
        in_feats: int,
        out_feats: int,
        num_rels: int,
        num_bases: int = 30,
        activation=F.relu,
        dropout: float = 0.2,
    ):
        super().__init__()
        self.in_feats = in_feats
        self.out_feats = out_feats
        self.num_rels = num_rels
        self.num_bases = min(num_bases, num_rels)
        self.activation = activation
        self.dropout = nn.Dropout(dropout)

        # Basis matrices for relation parameter sharing
        self.basis = nn.Parameter(torch.Tensor(self.num_bases, in_feats, out_feats))
        self.weights = nn.Parameter(torch.Tensor(num_rels, self.num_bases))
        self.self_loop_weight = nn.Parameter(torch.Tensor(in_feats, out_feats))
        self.bias = nn.Parameter(torch.zeros(out_feats))

        nn.init.xavier_uniform_(self.basis)
        nn.init.xavier_uniform_(self.weights)
        nn.init.xavier_uniform_(self.self_loop_weight)

    def forward(
        self,
        node_feats: torch.Tensor,
        src_nodes: torch.Tensor,
        dst_nodes: torch.Tensor,
        rel_types: torch.Tensor,
        num_nodes: int,
    ) -> torch.Tensor:
        """
        Message passing over relational edges with degree normalization.
        """
        device = node_feats.device
        # Compose relation-specific weight matrices from bases: [num_rels, in_feats, out_feats]
        rel_weights = torch.einsum("rb,bio->rio", self.weights, self.basis)

        # Output accumulator
        out = torch.zeros(num_nodes, self.out_feats, device=device)

        # Process each relation type
        for r in range(self.num_rels):
            mask = (rel_types == r)
            if not mask.any():
                continue
            r_src = src_nodes[mask]
            r_dst = dst_nodes[mask]

            # Transform source features
            msg = torch.matmul(node_feats[r_src], rel_weights[r])

            # In-degree normalization
            degrees = torch.bincount(r_dst, minlength=num_nodes).float().clamp(min=1.0)
            norm = 1.0 / degrees[r_dst].unsqueeze(-1)
            msg = msg * norm

            out.index_add_(0, r_dst, msg)

        # Add self-loop transformation
        self_loop = torch.matmul(node_feats, self.self_loop_weight)
        out = out + self_loop + self.bias

        if self.activation:
            out = self.activation(out)
        return self.dropout(out)


class DistMultDecoder(nn.Module):
    """
    DistMult decoder for predicting relation link existence.
    Score = sum(head * relation * tail, dim=-1)
    """

    def __init__(self, num_rels: int, embed_dim: int):
        super().__init__()
        self.rel_embeddings = nn.Parameter(torch.Tensor(num_rels, embed_dim))
        nn.init.xavier_uniform_(self.rel_embeddings)

    def forward(
        self,
        node_embeds: torch.Tensor,
        head_indices: torch.Tensor,
        rel_indices: torch.Tensor,
        tail_indices: torch.Tensor,
    ) -> torch.Tensor:
        h = node_embeds[head_indices]
        r = self.rel_embeddings[rel_indices]
        t = node_embeds[tail_indices]
        score = torch.sum(h * r * t, dim=-1)
        return score


class RGCNModel(nn.Module):
    """
    Full RGCN Link Prediction Model with DistMult Decoder.
    """

    def __init__(
        self,
        in_feats: int,
        hidden_feats: int,
        out_feats: int,
        num_rels: int,
        num_layers: int = 2,
        num_bases: int = 30,
        dropout: float = 0.2,
    ):
        super().__init__()
        self.num_layers = num_layers
        self.layers = nn.ModuleList()

        # Input layer
        self.layers.append(
            RGCNLayer(in_feats, hidden_feats, num_rels, num_bases, activation=F.relu, dropout=dropout)
        )
        # Intermediate layers
        for _ in range(num_layers - 2):
            self.layers.append(
                RGCNLayer(hidden_feats, hidden_feats, num_rels, num_bases, activation=F.relu, dropout=dropout)
            )
        # Final embedding layer
        if num_layers > 1:
            self.layers.append(
                RGCNLayer(hidden_feats, out_feats, num_rels, num_bases, activation=None, dropout=dropout)
            )

        self.decoder = DistMultDecoder(num_rels=num_rels, embed_dim=out_feats)

    def get_embeddings(
        self,
        node_feats: torch.Tensor,
        src_nodes: torch.Tensor,
        dst_nodes: torch.Tensor,
        rel_types: torch.Tensor,
        num_nodes: int,
    ) -> torch.Tensor:
        x = node_feats
        for layer in self.layers:
            x = layer(x, src_nodes, dst_nodes, rel_types, num_nodes)
        return x

    def forward(
        self,
        node_feats: torch.Tensor,
        graph_src: torch.Tensor,
        graph_dst: torch.Tensor,
        graph_rel: torch.Tensor,
        num_nodes: int,
        query_heads: torch.Tensor,
        query_rels: torch.Tensor,
        query_tails: torch.Tensor,
    ) -> torch.Tensor:
        node_embeds = self.get_embeddings(node_feats, graph_src, graph_dst, graph_rel, num_nodes)
        scores = self.decoder(node_embeds, query_heads, query_rels, query_tails)
        return scores


# ══════════════════════════════════════════════════════════════════════════
# RGCN TRAINER PIPELINE
# ══════════════════════════════════════════════════════════════════════════

class RGCNTrainer:
    """
    Manages data preparation, negative sampling, multi-epoch RGCN training,
    DistMult decoding, validation, early stopping, and TensorBoard telemetry.
    """

    def __init__(
        self,
        triples_path: Optional[Path] = None,
        features_path: Optional[Path] = None,
        model_save_path: Optional[Path] = None,
        hidden_dim: int = 128,
        out_dim: int = 128,
        num_layers: int = 2,
        num_epochs: int = 100,
        lr: float = 0.001,
        neg_samples: int = 10,
        patience: int = 15,
        device: Optional[str] = None,
    ):
        self.triples_path = triples_path or (Path(settings.processed_data_dir) / "edges.tsv")
        self.features_path = features_path or (Path(settings.processed_data_dir) / "node_features.npz")
        self.model_save_path = model_save_path or (Path(settings.embeddings_dir) / "rgcn_best.pt")
        self.model_save_path.parent.mkdir(parents=True, exist_ok=True)

        rgcn_cfg = cfg.get("models", {}).get("rgcn", {})
        self.hidden_dim = hidden_dim or rgcn_cfg.get("hidden_channels", 128)
        self.out_dim = out_dim or self.hidden_dim
        self.num_layers = num_layers or rgcn_cfg.get("num_layers", 2)
        self.num_epochs = num_epochs or rgcn_cfg.get("num_epochs", 100)
        self.lr = lr or rgcn_cfg.get("learning_rate", 0.001)
        self.neg_samples = neg_samples
        self.patience = patience

        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")

        # TensorBoard directory
        tb_dir = Path(settings.log_dir) / "tensorboard" / "rgcn"
        tb_dir.mkdir(parents=True, exist_ok=True)
        self.writer = SummaryWriter(log_dir=str(tb_dir))

        self.entity_to_id: Dict[str, int] = {}
        self.id_to_entity: Dict[int, str] = {}
        self.relation_to_id: Dict[str, int] = {}
        self.id_to_relation: Dict[int, str] = {}

    def prepare_data(self) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Load triples, encode entity and relation indices, and align node features.
        Returns:
            (node_features, train_triples, val_triples, test_triples, graph_src, graph_dst)
        """
        if not self.triples_path.exists():
            from src.train_complex import create_fallback_triples
            create_fallback_triples(self.triples_path)

        df = pd.read_csv(self.triples_path, sep="\t", dtype=str)
        if not {"head", "relation", "tail"}.issubset(set(df.columns)):
            df = df.iloc[:, :3]
            df.columns = ["head", "relation", "tail"]

        df = df.dropna(subset=["head", "relation", "tail"])

        # Build vocabulary mappings
        entities = sorted(list(set(df["head"]).union(set(df["tail"]))))
        relations = sorted(list(set(df["relation"])))

        self.entity_to_id = {e: i for i, e in enumerate(entities)}
        self.id_to_entity = {i: e for e, i in self.entity_to_id.items()}
        self.relation_to_id = {r: i for i, r in enumerate(relations)}
        self.id_to_relation = {i: r for r, i in self.relation_to_id.items()}

        logger.info(
            f"[RGCN] Entities: {len(entities):,}, Relations: {len(relations):,}, Triples: {len(df):,}"
        )

        head_indices = np.array([self.entity_to_id[h] for h in df["head"]], dtype=np.int64)
        rel_indices = np.array([self.relation_to_id[r] for r in df["relation"]], dtype=np.int64)
        tail_indices = np.array([self.entity_to_id[t] for t in df["tail"]], dtype=np.int64)

        all_triples = np.stack([head_indices, rel_indices, tail_indices], axis=1)

        # Shuffle and split 80/10/10
        rng = np.random.default_rng(42)
        perm = rng.permutation(len(all_triples))
        all_triples = all_triples[perm]

        n_train = int(len(all_triples) * 0.8)
        n_val = int(len(all_triples) * 0.1)

        train_triples = torch.tensor(all_triples[:n_train], dtype=torch.long)
        val_triples = torch.tensor(all_triples[n_train:n_train + n_val], dtype=torch.long)
        test_triples = torch.tensor(all_triples[n_train + n_val:], dtype=torch.long)

        # Load or generate pre-computed node features
        num_nodes = len(entities)
        node_feats = self._load_or_create_features(num_nodes)

        return (
            node_feats.to(self.device),
            train_triples.to(self.device),
            val_triples.to(self.device),
            test_triples.to(self.device),
        )

    def _load_or_create_features(self, num_nodes: int) -> torch.Tensor:
        """Load node features from .npz or initialize domain feature vectors."""
        feature_dim = 128
        if self.features_path.exists():
            try:
                npz = np.load(self.features_path, allow_pickle=True)
                ids = npz["ids"]
                raw_feats = npz["features"]
                feat_map = {eid: raw_feats[i] for i, eid in enumerate(ids)}
                aligned_feats = np.zeros((num_nodes, raw_feats.shape[1]), dtype=np.float32)
                for eid, idx in self.entity_to_id.items():
                    if eid in feat_map:
                        aligned_feats[idx] = feat_map[eid]
                    else:
                        aligned_feats[idx] = np.random.normal(0, 0.1, raw_feats.shape[1])
                logger.info(f"[RGCN] Loaded aligned features: shape={aligned_feats.shape}")
                return torch.tensor(aligned_feats, dtype=torch.float32)
            except Exception as e:
                logger.warning(f"[RGCN] Could not load {self.features_path}: {e}")

        # Fallback: Xavier random initialization feature matrix
        logger.info(f"[RGCN] Initializing synthetic entity features ({num_nodes}, {feature_dim})...")
        feats = torch.empty(num_nodes, feature_dim)
        nn.init.xavier_uniform_(feats)
        return feats

    def sample_negatives(
        self,
        pos_triples: torch.Tensor,
        num_nodes: int,
        num_neg_per_pos: int = 10
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Sample 10 corrupted head or tail negatives per positive triple.
        """
        batch_size = pos_triples.size(0)
        h = pos_triples[:, 0].repeat_interleave(num_neg_per_pos)
        r = pos_triples[:, 1].repeat_interleave(num_neg_per_pos)
        t = pos_triples[:, 2].repeat_interleave(num_neg_per_pos)

        # Corrupt 50% head, 50% tail
        rand_nodes = torch.randint(0, num_nodes, (batch_size * num_neg_per_pos,), device=pos_triples.device)
        mask = torch.rand(batch_size * num_neg_per_pos, device=pos_triples.device) > 0.5
        neg_h = torch.where(mask, rand_nodes, h)
        neg_t = torch.where(mask, t, rand_nodes)

        return neg_h, r, neg_t

    def evaluate(
        self,
        model: RGCNModel,
        node_feats: torch.Tensor,
        graph_src: torch.Tensor,
        graph_dst: torch.Tensor,
        graph_rel: torch.Tensor,
        eval_triples: torch.Tensor,
        num_nodes: int,
    ) -> Dict[str, float]:
        """Evaluate MRR and Hits@10 on evaluation set."""
        model.eval()
        with torch.no_grad():
            node_embeds = model.get_embeddings(node_feats, graph_src, graph_dst, graph_rel, num_nodes)
            h = eval_triples[:, 0]
            r = eval_triples[:, 1]
            t = eval_triples[:, 2]

            pos_scores = model.decoder(node_embeds, h, r, t)

            # Sample 50 random corruptions per triple to compute ranked metrics
            num_eval_samples = min(len(eval_triples), 500)
            sub_h = h[:num_eval_samples]
            sub_r = r[:num_eval_samples]
            sub_t = t[:num_eval_samples]
            sub_pos = pos_scores[:num_eval_samples]

            ranks = []
            for i in range(num_eval_samples):
                neg_tails = torch.randint(0, num_nodes, (50,), device=self.device)
                q_h = sub_h[i].expand(50)
                q_r = sub_r[i].expand(50)
                neg_scores = model.decoder(node_embeds, q_h, q_r, neg_tails)
                rank = (neg_scores >= sub_pos[i]).sum().item() + 1
                ranks.append(rank)

            ranks_arr = np.array(ranks)
            mrr = float(np.mean(1.0 / ranks_arr))
            hit_10 = float(np.mean(ranks_arr <= 10))

            return {"mrr": mrr, "hit@10": hit_10}

    def train(self) -> Dict[str, Any]:
        """Execute complete RGCN training loop with DistMult decoder."""
        set_seed(42)
        node_feats, train_triples, val_triples, test_triples = self.prepare_data()
        num_nodes = node_feats.size(0)
        in_feats = node_feats.size(1)
        num_rels = len(self.relation_to_id)

        # Graph edges used for message passing are the training triples
        graph_src = train_triples[:, 0]
        graph_rel = train_triples[:, 1]
        graph_dst = train_triples[:, 2]

        model = RGCNModel(
            in_feats=in_feats,
            hidden_feats=self.hidden_dim,
            out_feats=self.out_dim,
            num_rels=num_rels,
            num_layers=self.num_layers,
            num_bases=30,
            dropout=0.2,
        ).to(self.device)

        optimizer = torch.optim.Adam(model.parameters(), lr=self.lr, weight_decay=1e-4)
        criterion = nn.BCEWithLogitsLoss()

        logger.info(
            f"[RGCN] Training model: layers={self.num_layers}, "
            f"in_dim={in_feats}, hidden={self.hidden_dim}, out={self.out_dim}, "
            f"neg_ratio={self.neg_samples}"
        )

        best_val_mrr = -1.0
        best_epoch = 0
        patience_counter = 0

        for epoch in range(1, self.num_epochs + 1):
            model.train()
            optimizer.zero_grad()

            # Compute node embeddings once per epoch, then decode positive and negative triples
            node_embeds = model.get_embeddings(node_feats, graph_src, graph_dst, graph_rel, num_nodes)
            pos_scores = model.decoder(node_embeds, train_triples[:, 0], train_triples[:, 1], train_triples[:, 2])

            # Sample 10 negative triples per positive
            neg_h, neg_r, neg_t = self.sample_negatives(train_triples, num_nodes, self.neg_samples)
            neg_scores = model.decoder(node_embeds, neg_h, neg_r, neg_t)

            # Labels: 1 for positives, 0 for negatives
            all_scores = torch.cat([pos_scores, neg_scores])
            all_labels = torch.cat([
                torch.ones_like(pos_scores),
                torch.zeros_like(neg_scores)
            ])

            loss = criterion(all_scores, all_labels)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()

            # TensorBoard logging
            self.writer.add_scalar("Loss/train", loss.item(), epoch)

            # Validation step every 5 epochs
            if epoch % 5 == 0 or epoch == self.num_epochs:
                val_metrics = self.evaluate(
                    model, node_feats, graph_src, graph_dst, graph_rel, val_triples, num_nodes
                )
                self.writer.add_scalar("Metrics/val_mrr", val_metrics["mrr"], epoch)
                self.writer.add_scalar("Metrics/val_hit10", val_metrics["hit@10"], epoch)

                logger.info(
                    f"Epoch {epoch:03d}/{self.num_epochs:03d} | "
                    f"Train Loss: {loss.item():.4f} | "
                    f"Val MRR: {val_metrics['mrr']:.4f} | Val Hit@10: {val_metrics['hit@10']:.4f}"
                )

                # Early stopping check
                if val_metrics["mrr"] > best_val_mrr:
                    best_val_mrr = val_metrics["mrr"]
                    best_epoch = epoch
                    patience_counter = 0

                    # Save best model checkpoint
                    self._save_checkpoint(model, val_metrics)
                else:
                    patience_counter += 1
                    if patience_counter >= self.patience:
                        logger.warning(
                            f"[RGCN] Early stopping triggered at epoch {epoch}. "
                            f"Best Val MRR: {best_val_mrr:.4f} at epoch {best_epoch}."
                        )
                        break

        # Final evaluation on test set
        test_metrics = self.evaluate(
            model, node_feats, graph_src, graph_dst, graph_rel, test_triples, num_nodes
        )
        logger.success("==================================================")
        logger.success(f"[RGCN] Best Model Checkpoint at Epoch {best_epoch}")
        logger.success(f"  Test MRR:    {test_metrics['mrr']:.4f}")
        logger.success(f"  Test Hit@10: {test_metrics['hit@10']:.4f}")
        logger.success(f"  Saved to:    {self.model_save_path}")
        logger.success("==================================================")

        self.writer.close()
        return {
            "best_epoch": best_epoch,
            "val_mrr": best_val_mrr,
            "test_mrr": test_metrics["mrr"],
            "test_hit10": test_metrics["hit@10"],
            "model_path": str(self.model_save_path),
        }

    def _save_checkpoint(self, model: RGCNModel, metrics: Dict[str, float]) -> None:
        """Save model weights and entity/relation vocabularies."""
        checkpoint = {
            "model_state_dict": model.state_dict(),
            "entity_to_id": self.entity_to_id,
            "id_to_entity": self.id_to_entity,
            "relation_to_id": self.relation_to_id,
            "id_to_relation": self.id_to_relation,
            "hidden_dim": self.hidden_dim,
            "out_dim": self.out_dim,
            "num_layers": self.num_layers,
            "metrics": metrics,
        }
        torch.save(checkpoint, self.model_save_path)


def train_rgcn_pipeline(
    triples_path: Optional[Path] = None,
    features_path: Optional[Path] = None,
    hidden_dim: int = 128,
    num_layers: int = 2,
    num_epochs: int = 100,
    lr: float = 0.001,
) -> Dict[str, Any]:
    """Convenience pipeline function to train RGCN model."""
    trainer = RGCNTrainer(
        triples_path=triples_path,
        features_path=features_path,
        hidden_dim=hidden_dim,
        num_layers=num_layers,
        num_epochs=num_epochs,
        lr=lr,
    )
    return trainer.train()


def main():
    parser = argparse.ArgumentParser(description="Train RGCN model for drug repurposing.")
    parser.add_argument("--triples", type=str, default=None)
    parser.add_argument("--features", type=str, default=None)
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--hidden", type=int, default=128)
    parser.add_argument("--layers", type=int, default=2)
    parser.add_argument("--lr", type=float, default=0.001)
    args = parser.parse_args()

    train_rgcn_pipeline(
        triples_path=Path(args.triples) if args.triples else None,
        features_path=Path(args.features) if args.features else None,
        hidden_dim=args.hidden,
        num_layers=args.layers,
        num_epochs=args.epochs,
        lr=args.lr,
    )


if __name__ == "__main__":
    main()
