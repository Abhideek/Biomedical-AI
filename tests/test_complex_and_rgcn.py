"""
tests/test_complex_and_rgcn.py
==============================
Unit tests for ComplEx and RGCN model forward pass, layers, and DistMult decoder.
"""

import pytest
import torch
from src.train_rgcn import DistMultDecoder, RGCNLayer, RGCNModel


def test_distmult_decoder():
    num_rels = 5
    embed_dim = 16
    decoder = DistMultDecoder(num_rels=num_rels, embed_dim=embed_dim)

    num_nodes = 10
    node_embeds = torch.randn(num_nodes, embed_dim)

    head_idx = torch.tensor([0, 1, 2], dtype=torch.long)
    rel_idx = torch.tensor([1, 2, 0], dtype=torch.long)
    tail_idx = torch.tensor([3, 4, 5], dtype=torch.long)

    scores = decoder(node_embeds, head_idx, rel_idx, tail_idx)
    assert scores.shape == (3,)
    assert not torch.isnan(scores).any()


def test_rgcn_layer_forward():
    num_nodes = 6
    in_feats = 8
    out_feats = 16
    num_rels = 3

    layer = RGCNLayer(in_feats=in_feats, out_feats=out_feats, num_rels=num_rels, num_bases=2)

    node_feats = torch.randn(num_nodes, in_feats)
    src_nodes = torch.tensor([0, 1, 2, 3], dtype=torch.long)
    dst_nodes = torch.tensor([1, 2, 3, 4], dtype=torch.long)
    rel_types = torch.tensor([0, 1, 2, 0], dtype=torch.long)

    out = layer(node_feats, src_nodes, dst_nodes, rel_types, num_nodes)
    assert out.shape == (num_nodes, out_feats)
    assert not torch.isnan(out).any()


def test_rgcn_full_model_forward():
    num_nodes = 8
    in_feats = 12
    hidden_feats = 16
    out_feats = 16
    num_rels = 4

    model = RGCNModel(
        in_feats=in_feats,
        hidden_feats=hidden_feats,
        out_feats=out_feats,
        num_rels=num_rels,
        num_layers=2
    )

    node_feats = torch.randn(num_nodes, in_feats)
    graph_src = torch.tensor([0, 1, 2, 3, 4], dtype=torch.long)
    graph_dst = torch.tensor([1, 2, 3, 4, 5], dtype=torch.long)
    graph_rel = torch.tensor([0, 1, 2, 3, 0], dtype=torch.long)

    q_h = torch.tensor([0, 2], dtype=torch.long)
    q_r = torch.tensor([1, 3], dtype=torch.long)
    q_t = torch.tensor([2, 5], dtype=torch.long)

    scores = model(node_feats, graph_src, graph_dst, graph_rel, num_nodes, q_h, q_r, q_t)
    assert scores.shape == (2,)
    assert not torch.isnan(scores).any()
