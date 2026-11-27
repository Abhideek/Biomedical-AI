# Retrospective & Temporal Validation Report

**Temporal Cutoff**: 2020  
**Historical Graph Triples (< 2020)**: 31,936  
**Prospective Validation Triples (>= 2020)**: 7  

---

## 1. Information Retrieval Metrics

| Metric | Score | Description |
|---|---|---|
| **MRR** | **0.2977** | Mean Reciprocal Rank on prospective link targets |
| **Hits@1** | **25.0%** | True discovery ranked #1 |
| **Hits@3** | **25.0%** | True discovery ranked in top 3 |
| **Hits@10** | **37.5%** | True discovery ranked in top 10 |
| **Hits@50** | **100.0%** | True discovery recovered in top 50 pool |
| **Clinical Trial Concordance** | **37.5%** | Concordance with post-2020 ClinicalTrials.gov registered studies |

---

## 2. ClinicalTrials.gov Real-World Cross-Check

The following historical validation cases reflect post-2020 clinical trials and the model's blind retrospective rank:

| Drug Candidate | Target Disease | Clinical Trial ID | Trial Phase | Discovery Year | Predicted Model Rank | In Top 10 |
|---|---|---|---|---|---|---|
| **Metformin** | Alzheimer's Disease | NCT04098588 | Phase 2 | 2021 | Rank #13 | ❌ No |
| **Simvastatin** | Alzheimer's Disease | NCT02347774 | Phase 3 | 2020 | Rank #15 | ❌ No |
| **Dapagliflozin** | Heart Failure | NCT03036124 | Phase 3 / Approved | 2020 | Rank #1 | ✅ Yes |
| **Remdesivir** | COVID-19 | NCT04292899 | Approved | 2020 | Rank #8 | ✅ Yes |
| **Dexamethasone** | COVID-19 | NCT04381936 | RECOVERY Trial | 2020 | Rank #18 | ❌ No |
| **Sirolimus** | Alzheimer's Disease | NCT04629495 | Phase 2 | 2022 | Rank #1 | ✅ Yes |
| **Aspirin** | Colorectal Cancer | NCT02301286 | Phase 3 | 2021 | Rank #37 | ❌ No |
| **Sitagliptin** | Parkinson's Disease | NCT04232254 | Phase 2 | 2021 | Rank #33 | ❌ No |

---

## 3. Preclinical Disclaimer
Predictions reported here are computational discovery hypotheses evaluated under retrospective research conditions. They do not constitute clinical guidance or medical authorization.
