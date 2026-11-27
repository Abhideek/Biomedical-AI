// frontend/src/pages/Dashboard.tsx
import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Search,
  Sparkles,
  Layers,
  Cpu,
  Network,
  Infinity as InfinityIcon,
  ArrowRight,
  Database,
  ShieldCheck,
  Clock,
  Loader2,
  AlertCircle,
  FlaskConical,
} from 'lucide-react';
import PageContainer from '@/components/layout/PageContainer';
import HeroGraphVisual from '@/components/graph/HeroGraphVisual';
import Button from '@/components/ui/Button';
import Badge from '@/components/ui/Badge';
import Skeleton from '@/components/ui/Skeleton';
import EmptyState from '@/components/ui/EmptyState';
import ErrorState from '@/components/ui/ErrorState';
import { api, Prediction } from '@/lib/api';
import { formatScore } from '@/lib/utils';

export default function Dashboard() {
  const navigate = useNavigate();
  const [searchInput, setSearchInput] = useState('');
  const [activeQuery, setActiveQuery] = useState('');

  // Prediction query triggered when search is submitted
  const {
    data: predictionData,
    isLoading: isSearching,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ['predict_dashboard', activeQuery],
    queryFn: () =>
      api.predict({
        disease_name: activeQuery,
        top_k: 5,
        include_evidence: true,
      }),
    enabled: Boolean(activeQuery.trim()),
    retry: 1,
  });

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchInput.trim()) {
      setActiveQuery(searchInput.trim());
    }
  };

  const handleQuickSelect = (disease: string) => {
    setSearchInput(disease);
    setActiveQuery(disease);
  };

  // Determine current dashboard view state:
  // 'initial' | 'searching' | 'results' | 'empty' | 'error'
  const currentState = isSearching
    ? 'searching'
    : isError
    ? 'error'
    : activeQuery && predictionData?.predictions?.length === 0
    ? 'empty'
    : activeQuery && predictionData?.predictions?.length
    ? 'results'
    : 'initial';

  return (
    <PageContainer>
      {/* ─── HERO SECTION ─── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center pt-2 pb-10">
        {/* Left Column: Heading, Subtitle & Large Search Input */}
        <div className="lg:col-span-7 space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full border border-sky-400/30 bg-sky-400/10 text-sky-400 text-xs font-semibold uppercase tracking-wider animate-fade-in">
            <Sparkles size={13} />
            <span>Biomedical Knowledge Graph & Graph ML</span>
          </div>

          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight leading-[1.12]" style={{ color: 'var(--text-primary)' }}>
            AI-Powered Drug Repurposing <br />
            <span className="gradient-text">for a Healthier Tomorrow</span>
          </h1>

          <p className="text-base sm:text-lg max-w-xl leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
            Discover new uses for existing drugs using biomedical knowledge graphs,
            multi-omics data and advanced graph learning.
          </p>

          {/* Large Search Box */}
          <form onSubmit={handleSearchSubmit} className="pt-2">
            <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2 p-2 rounded-2xl border border-border shadow-card bg-surface backdrop-blur-xl focus-within:border-sky-400/60 focus-within:shadow-glow-blue transition-all">
              <div className="flex items-center gap-3 px-3 py-2 flex-1">
                <Search size={22} className="text-sky-400 shrink-0" />
                <input
                  type="text"
                  value={searchInput}
                  onChange={(e) => setSearchInput(e.target.value)}
                  placeholder="Enter a disease (e.g. Alzheimer's disease, breast cancer, diabetes...)"
                  className="w-full bg-transparent text-sm sm:text-base outline-none font-medium placeholder:text-slate-500"
                  style={{ color: 'var(--text-primary)' }}
                  aria-label="Search disease"
                />
              </div>

              <Button
                type="submit"
                variant="primary"
                size="lg"
                loading={isSearching}
                className="shrink-0 rounded-xl"
              >
                <span>Search</span>
                <ArrowRight size={16} />
              </Button>
            </div>
          </form>

          {/* Quick Select Chips */}
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span style={{ color: 'var(--text-muted)' }}>Suggestions:</span>
            {[
              "Alzheimer's disease",
              "Parkinson's disease",
              "Type 2 diabetes",
              "Breast cancer",
              "Heart failure",
            ].map((d) => (
              <button
                key={d}
                type="button"
                onClick={() => handleQuickSelect(d)}
                className="px-2.5 py-1 rounded-lg border border-border hover:border-sky-400/50 hover:bg-sky-400/5 transition-colors focus-ring"
                style={{ color: 'var(--text-secondary)' }}
              >
                {d}
              </button>
            ))}
          </div>
        </div>

        {/* Right Column: Hero Visual — 3D Molecular / Knowledge Graph Sphere */}
        <div className="lg:col-span-5 relative flex items-center justify-center">
          <HeroGraphVisual />
        </div>
      </div>

      {/* ─── FEATURE CARDS BELOW HERO ─── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-12">
        {/* Card 1 */}
        <div className="card card-glow p-5 flex flex-col justify-between border-sky-400/20">
          <div>
            <span className="text-3xl font-extrabold font-mono text-sky-500 dark:text-sky-400 block mb-1">
              8+
            </span>
            <h3 className="text-sm font-bold text-slate-900 dark:text-slate-200">Data Sources</h3>
            <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">
              DrugBank, PubMed, CTD, GTEx, STRING, HPA, SIDER & ClinicalTrials.gov
            </p>
          </div>
        </div>

        {/* Card 2 */}
        <div className="card card-glow p-5 flex flex-col justify-between border-purple-400/20">
          <div>
            <span className="text-3xl font-extrabold font-mono text-purple-600 dark:text-purple-400 block mb-1">
              2
            </span>
            <h3 className="text-sm font-bold text-slate-900 dark:text-slate-200">Graph Models</h3>
            <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">
              ComplEx & Relational Graph Convolutional Networks (RGCN)
            </p>
          </div>
        </div>

        {/* Card 3 */}
        <div
          onClick={() => navigate('/graph')}
          className="card card-glow p-5 flex flex-col justify-between border-emerald-400/20 cursor-pointer hover:border-emerald-400/40 transition-colors group"
        >
          <div>
            <span className="text-3xl font-extrabold font-mono text-emerald-600 dark:text-emerald-400 block mb-1">
              3D
            </span>
            <h3 className="text-sm font-bold text-slate-900 dark:text-slate-200 group-hover:text-emerald-600 dark:group-hover:text-emerald-300 transition-colors">
              Knowledge Graph
            </h3>
            <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">
              Interactive WebGL multi-hop topology visualization
            </p>
          </div>
        </div>

        {/* Card 4 */}
        <div className="card card-glow p-5 flex flex-col justify-between border-pink-400/20">
          <div>
            <span className="text-3xl font-extrabold font-mono text-pink-600 dark:text-pink-400 block mb-1">
              ∞
            </span>
            <h3 className="text-sm font-bold text-slate-900 dark:text-slate-200">Possibilities</h3>
            <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">
              Better treatments, faster clinical advancement
            </p>
          </div>
        </div>
      </div>

      {/* ─── DYNAMIC DASHBOARD STATES ─── */}
      <div className="mt-8">
        {/* 1. SEARCHING STATE */}
        {currentState === 'searching' && (
          <div className="card p-8 text-center space-y-4 max-w-xl mx-auto border-sky-400/30">
            <div className="flex justify-center">
              <Loader2 size={32} className="text-sky-500 dark:text-sky-400 animate-spin" />
            </div>
            <h3 className="text-lg font-bold text-slate-900 dark:text-white">
              Searching Knowledge Graph for {activeQuery}...
            </h3>
            <p className="text-xs text-slate-600 dark:text-slate-400 max-w-md mx-auto">
              Running ComplEx and RGCN link prediction, applying SIDER safety contraindications,
              and calculating longitudinal survival milestones.
            </p>
            <div className="space-y-2 pt-2">
              <Skeleton height={16} className="w-3/4 mx-auto" />
              <Skeleton height={16} className="w-1/2 mx-auto" />
            </div>
          </div>
        )}

        {/* 2. RESULTS STATE (INLINE PREVIEW & NAVIGATION TO FULL RESULTS) */}
        {currentState === 'results' && predictionData && (
          <div className="space-y-4 animate-fade-in">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-xl font-bold flex items-center gap-2" style={{ color: 'var(--text-primary)' }}>
                  <span>Top Candidates for</span>
                  <span className="gradient-text">{predictionData.disease}</span>
                </h2>
                <p className="text-xs text-slate-600 dark:text-slate-400">
                  Showing top candidates scored by graph machine learning
                </p>
              </div>

              <Button
                variant="primary"
                size="sm"
                onClick={() => navigate(`/results?disease=${encodeURIComponent(predictionData.disease)}`)}
                className="gap-2"
              >
                <span>View Full Results ({predictionData.total})</span>
                <ArrowRight size={14} />
              </Button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {predictionData.predictions.map((p) => (
                <div
                  key={p.drug_id}
                  onClick={() =>
                    navigate(
                      `/prediction/${encodeURIComponent(p.drug_id)}/${encodeURIComponent(
                        predictionData.disease
                      )}`
                    )
                  }
                  className="card card-glow p-5 cursor-pointer flex flex-col justify-between group hover:border-sky-400/40"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2 mb-2">
                      <div className="flex items-center gap-2">
                        <span className="w-6 h-6 rounded-md bg-slate-100 dark:bg-white/5 border border-border flex items-center justify-center text-xs font-mono font-bold text-sky-600 dark:text-sky-400">
                          #{p.rank}
                        </span>
                        <h4 className="font-bold text-base text-slate-900 dark:text-white group-hover:text-sky-600 dark:group-hover:text-sky-300 transition-colors">
                          {p.drug_name}
                        </h4>
                      </div>
                      <span className="font-mono font-bold text-sky-600 dark:text-sky-400 text-sm">
                        {formatScore(p.score)}
                      </span>
                    </div>

                    <div className="score-bar-track mb-3">
                      <div
                        className="score-bar-fill"
                        style={{ width: `${Math.min(100, p.score * 100)}%` }}
                      />
                    </div>

                    <p className="text-xs text-slate-600 dark:text-slate-300 line-clamp-2 mb-3">
                      {p.evidence}
                    </p>
                  </div>

                  <div className="flex items-center justify-between pt-3 border-t border-border text-2xs text-slate-500 dark:text-slate-400">
                    <span className="px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 font-semibold truncate max-w-[140px]">
                      {p.safety_check.split(':')[0] || 'Safe'}
                    </span>
                    <span className="flex items-center gap-1 font-medium text-slate-700 dark:text-slate-300">
                      <Clock size={11} className="text-sky-500 dark:text-sky-400" />
                      {p.time_to_approval.split('(')[0] || '~3.5 yrs'}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 3. EMPTY STATE */}
        {currentState === 'empty' && (
          <EmptyState
            title={`No candidates found for "${activeQuery}"`}
            description="The biomedical knowledge graph has no link prediction candidates meeting the threshold for this indication."
            actionLabel="Try Another Disease"
            onAction={() => {
              setSearchInput('');
              setActiveQuery('');
            }}
          />
        )}

        {/* 4. ERROR STATE */}
        {currentState === 'error' && (
          <ErrorState
            title="Prediction Pipeline Failure"
            message={(error as Error)?.message || 'Unable to connect to inference server.'}
            onRetry={() => refetch()}
          />
        )}

        {/* 5. INITIAL STATE (WHEN NO SEARCH HAS BEEN RUN) */}
        {currentState === 'initial' && (
          <div className="border border-border rounded-2xl p-8 text-center bg-surface/80 backdrop-blur-sm max-w-2xl mx-auto shadow-card">
            <FlaskConical size={36} className="text-sky-500/70 dark:text-sky-400/60 mx-auto mb-3" />
            <h3 className="text-base font-bold text-slate-900 dark:text-slate-200">
              Ready for Candidate Evaluation
            </h3>
            <p className="text-xs text-slate-600 dark:text-slate-400 max-w-md mx-auto mt-1">
              Select one of the suggested indications above or enter any complex disease to discover
              computationally validated drug repurposing hypotheses.
            </p>
          </div>
        )}
      </div>
    </PageContainer>
  );
}
