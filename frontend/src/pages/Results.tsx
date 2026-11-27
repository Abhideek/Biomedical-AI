// frontend/src/pages/Results.tsx
import React, { useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  ArrowLeft,
  Filter,
  Download,
  ShieldCheck,
  ShieldAlert,
  Clock,
  ExternalLink,
  Activity,
  Layers,
  Sparkles,
  AlertTriangle,
} from 'lucide-react';
import PageContainer from '@/components/layout/PageContainer';
import SearchBar from '@/components/ui/SearchBar';
import Button from '@/components/ui/Button';
import Badge from '@/components/ui/Badge';
import DataTable, { Column } from '@/components/ui/DataTable';
import Skeleton from '@/components/ui/Skeleton';
import EmptyState from '@/components/ui/EmptyState';
import ErrorState from '@/components/ui/ErrorState';
import { api, Prediction } from '@/lib/api';
import { formatScore } from '@/lib/utils';

export default function Results() {
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();

  const diseaseQuery = searchParams.get('disease') || "Alzheimer's Disease";
  const [filterRisk, setFilterRisk] = useState<string>('ALL');

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ['predict_results', diseaseQuery],
    queryFn: () =>
      api.predict({
        disease_name: diseaseQuery,
        top_k: 50,
        include_evidence: true,
      }),
    enabled: Boolean(diseaseQuery),
  });

  const handleSearch = (newDisease: string) => {
    setSearchParams({ disease: newDisease });
  };

  const handleExportCSV = () => {
    if (!data?.predictions) return;
    const headers = ['#', 'Drug Name', 'Drug ID', 'Score', 'Safety Risk', 'Time to Approval'];
    const rows = data.predictions.map((p) => [
      p.rank,
      `"${p.drug_name}"`,
      p.drug_id,
      p.score,
      `"${p.safety_check}"`,
      `"${p.time_to_approval}"`,
    ]);
    const csvContent = 'data:text/csv;charset=utf-8,' + [headers.join(','), ...rows.map((e) => e.join(','))].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `${diseaseQuery.replace(/\s+/g, '_')}_repurposing_results.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  // Compute Statistics for Top Banner
  const predictions = data?.predictions || [];
  const totalCandidates = predictions.length;
  const avgScore =
    totalCandidates > 0
      ? (predictions.reduce((acc, curr) => acc + curr.score, 0) / totalCandidates) * 100
      : 0;
  const withSafety = predictions.filter((p) => p.safety_check && p.safety_check !== 'N/A').length;
  const withSurvival = predictions.filter((p) => p.time_to_approval && p.time_to_approval !== 'N/A').length;

  // Filter predictions
  const filteredPredictions = predictions.filter((p) => {
    if (filterRisk === 'ALL') return true;
    if (filterRisk === 'LOW') return p.safety_check.toLowerCase().includes('low');
    if (filterRisk === 'MODERATE') return p.safety_check.toLowerCase().includes('moderate');
    if (filterRisk === 'HIGH') return p.safety_check.toLowerCase().includes('high') || p.safety_check.toLowerCase().includes('contraindicated');
    return true;
  });

  const columns: Column<Prediction>[] = [
    {
      key: 'rank',
      header: '#',
      sortable: true,
      className: 'w-14 font-mono font-bold text-slate-400',
      render: (item) => (
        <span className="flex items-center justify-center w-7 h-7 rounded-lg bg-slate-100 dark:bg-white/5 border border-border text-xs font-bold text-sky-600 dark:text-sky-400">
          {item.rank}
        </span>
      ),
    },
    {
      key: 'drug_name',
      header: 'Drug Name',
      sortable: true,
      render: (item) => (
        <div>
          <span className="font-bold text-sm block text-slate-900 dark:text-white group-hover:text-sky-600 dark:group-hover:text-sky-300 transition-colors">
            {item.drug_name}
          </span>
          <span className="font-mono text-2xs text-slate-500 dark:text-slate-400 block truncate max-w-[130px]">
            {item.drug_id}
          </span>
        </div>
      ),
    },
    {
      key: 'score',
      header: 'Score',
      sortable: true,
      className: 'w-48',
      render: (item) => (
        <div className="w-full max-w-[150px]">
          <div className="flex justify-between items-center text-xs mb-1">
            <span className="font-mono font-bold text-sky-400">{formatScore(item.score)}</span>
            <span className="text-2xs text-slate-500">GNN DistMult</span>
          </div>
          <div className="score-bar-track">
            <div className="score-bar-fill" style={{ width: `${Math.min(100, item.score * 100)}%` }} />
          </div>
        </div>
      ),
    },
    {
      key: 'safety_check',
      header: 'Safety',
      render: (item) => {
        const scLower = item.safety_check.toLowerCase();
        const isHigh = scLower.includes('high') || scLower.includes('contraindicated');
        const isMod = scLower.includes('moderate');
        const variant = isHigh ? 'error' : isMod ? 'warning' : 'success';
        const label = isHigh ? 'High Risk' : isMod ? 'Moderate Risk' : 'Low Risk';

        return (
          <div className="max-w-xs">
            <Badge variant={variant} className="mb-0.5">
              {label}
            </Badge>
            <p className="text-2xs text-slate-400 line-clamp-1">{item.safety_check}</p>
          </div>
        );
      },
    },
    {
      key: 'time_to_approval',
      header: 'Time to Approval',
      render: (item) => (
        <div className="flex items-center gap-1.5 text-xs font-medium text-slate-700 dark:text-slate-300">
          <Clock size={13} className="text-sky-500 dark:text-sky-400 shrink-0" />
          <span>{item.time_to_approval}</span>
        </div>
      ),
    },
    {
      key: 'actions',
      header: 'Action',
      className: 'text-right',
      render: (item) => (
        <div className="flex items-center justify-end" onClick={(e) => e.stopPropagation()}>
          <Button
            size="sm"
            variant="primary"
            onClick={() =>
              navigate(
                `/prediction/${encodeURIComponent(item.drug_id)}/${encodeURIComponent(
                  data?.disease || diseaseQuery
                )}`
              )
            }
            className="text-xs px-3 py-1.5 gap-1"
          >
            <span>View Evidence</span>
            <ExternalLink size={12} />
          </Button>
        </div>
      ),
    },
  ];

  return (
    <PageContainer>
      {/* ─── NAVIGATION & SEARCH STRIP ─── */}
      <div className="flex items-center justify-between gap-4 mb-6 flex-wrap">
        <Button variant="ghost" size="sm" onClick={() => navigate('/')} className="gap-2">
          <ArrowLeft size={16} />
          <span>Dashboard</span>
        </Button>
        <div className="flex-1 max-w-lg">
          <SearchBar onSearch={handleSearch} initialValue={diseaseQuery} />
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={handleExportCSV}
          disabled={!data?.predictions?.length}
          className="gap-1.5"
        >
          <Download size={14} />
          <span>Export CSV</span>
        </Button>
      </div>

      {/* ─── HEADER & SUBTITLE ─── */}
      <div className="mb-6">
        <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Drug Repurposing Results</h1>
        <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
          Top candidate drugs for <span className="text-sky-600 dark:text-sky-400 font-semibold">{data?.disease || diseaseQuery}</span>
        </p>
      </div>

      {/* ─── STATISTICS BANNER ─── */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <div className="card p-4 border-sky-500/20 bg-sky-500/5">
          <span className="text-2xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-400 block">
            Total Candidates
          </span>
          <span className="text-2xl font-bold font-mono text-slate-900 dark:text-white mt-1 block">
            {totalCandidates}
          </span>
        </div>
        <div className="card p-4 border-purple-500/20 bg-purple-500/5">
          <span className="text-2xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-400 block">
            Average Score
          </span>
          <span className="text-2xl font-bold font-mono text-purple-600 dark:text-purple-400 mt-1 block">
            {avgScore.toFixed(1)}%
          </span>
        </div>
        <div className="card p-4 border-emerald-500/20 bg-emerald-500/5">
          <span className="text-2xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-400 block">
            With Safety Information
          </span>
          <span className="text-2xl font-bold font-mono text-emerald-600 dark:text-emerald-400 mt-1 block">
            {withSafety} / {totalCandidates}
          </span>
        </div>
        <div className="card p-4 border-pink-500/20 bg-pink-500/5">
          <span className="text-2xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-400 block">
            With Survival Data
          </span>
          <span className="text-2xl font-bold font-mono text-pink-600 dark:text-pink-400 mt-1 block">
            {withSurvival} / {totalCandidates}
          </span>
        </div>
      </div>

      {/* ─── PRECLINICAL RESEARCH DISCLAIMER ─── */}
      <div className="card mb-6 border-amber-500/25 bg-amber-500/5 p-3.5 flex items-center gap-3">
        <AlertTriangle size={18} className="text-amber-500 dark:text-amber-400 shrink-0" />
        <p className="text-xs text-slate-700 dark:text-slate-300">
          <strong>Research Candidates Only:</strong> Predictions are computational hypotheses generated
          by graph neural networks and do not constitute approved clinical treatments. Preclinical and
          clinical trial evaluation is required.
        </p>
      </div>

      {/* ─── FILTER CONTROL BAR ─── */}
      <div className="flex items-center justify-between mb-4 flex-wrap gap-3">
        <div className="flex items-center gap-2 text-xs">
          <span className="text-slate-600 dark:text-slate-400 font-medium">Filter by Risk:</span>
          {['ALL', 'LOW', 'MODERATE', 'HIGH'].map((lvl) => (
            <button
              key={lvl}
              onClick={() => setFilterRisk(lvl)}
              className={`px-3 py-1 rounded-lg font-semibold transition-all ${
                filterRisk === lvl
                  ? 'bg-sky-500 dark:bg-sky-400 text-white dark:text-navy-950 shadow-sm'
                  : 'border border-border text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              {lvl === 'ALL' ? 'All' : `${lvl.charAt(0) + lvl.slice(1).toLowerCase()} Risk`}
            </button>
          ))}
        </div>
        <span className="text-xs text-slate-400 font-mono">
          Showing {filteredPredictions.length} of {totalCandidates} candidates
        </span>
      </div>

      {/* ─── RESULTS TABLE ─── */}
      {isLoading ? (
        <div className="card p-6 space-y-4">
          <Skeleton height={24} className="w-48" />
          <Skeleton height={32} className="w-full" />
          <Skeleton height={32} className="w-full" />
          <Skeleton height={32} className="w-full" />
          <Skeleton height={32} className="w-full" />
        </div>
      ) : isError ? (
        <ErrorState
          title="Inference Error"
          message={(error as Error)?.message || 'Failed to retrieve prediction results.'}
          onRetry={() => refetch()}
        />
      ) : filteredPredictions.length === 0 ? (
        <EmptyState
          title="No Matching Candidates"
          description={`No candidates matched the "${filterRisk}" risk criteria for ${diseaseQuery}.`}
          actionLabel="Clear Filter"
          onAction={() => setFilterRisk('ALL')}
        />
      ) : (
        <DataTable
          columns={columns}
          data={filteredPredictions}
          pageSize={12}
          searchable
          searchPlaceholder="Filter candidate drug names..."
          onRowClick={(item) =>
            navigate(
              `/prediction/${encodeURIComponent(item.drug_id)}/${encodeURIComponent(
                data?.disease || diseaseQuery
              )}`
            )
          }
        />
      )}
    </PageContainer>
  );
}
