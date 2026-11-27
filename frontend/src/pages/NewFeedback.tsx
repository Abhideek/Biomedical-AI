// frontend/src/pages/NewFeedback.tsx
import React, { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  ArrowLeft,
  Check,
  X,
  HelpCircle,
  Sparkles,
  Send,
  Clock,
  Activity,
  History,
  ShieldCheck,
  Loader2,
} from 'lucide-react';
import PageContainer from '@/components/layout/PageContainer';
import Button from '@/components/ui/Button';
import Badge from '@/components/ui/Badge';
import Skeleton from '@/components/ui/Skeleton';
import { api, FeedbackPayload } from '@/lib/api';
import { notify } from '@/components/ui/Toast';
import { formatScore, timeAgo } from '@/lib/utils';

export default function NewFeedback() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const queryClient = useQueryClient();

  const defaultDrug = searchParams.get('drug') || 'Metformin';
  const defaultDisease = searchParams.get('disease') || "Alzheimer's Disease";
  const defaultScore = parseFloat(searchParams.get('score') || '0.88');

  const [drugName, setDrugName] = useState(defaultDrug);
  const [diseaseName, setDiseaseName] = useState(defaultDisease);
  const [score, setScore] = useState(defaultScore);
  const [selectedRating, setSelectedRating] = useState<'Plausible' | 'Impossible' | 'Not Sure'>('Plausible');
  const [comments, setComments] = useState('');
  const [evaluatorName, setEvaluatorName] = useState('Dr. Clinical Researcher');

  // Fetch recent feedback for right panel
  const { data: recentList, isLoading: isRecentLoading } = useQuery({
    queryKey: ['feedback_recent_sidebar'],
    queryFn: () => api.getFeedback({ limit: 6 }),
  });

  const mutation = useMutation({
    mutationFn: (payload: FeedbackPayload) => api.submitFeedback(payload),
    onSuccess: (_, variables) => {
      notify.success(`Validation submitted! Recorded as ${variables.feedback}.`);
      queryClient.invalidateQueries({ queryKey: ['feedbackStats'] });
      queryClient.invalidateQueries({ queryKey: ['feedbackList'] });
      queryClient.invalidateQueries({ queryKey: ['feedback_recent_sidebar'] });
      navigate('/feedback');
    },
    onError: (err: Error) => {
      notify.error(`Failed to submit feedback: ${err.message}`);
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!drugName.trim() || !diseaseName.trim()) {
      notify.error('Please specify both drug name and target disease.');
      return;
    }

    const payload: FeedbackPayload = {
      drug_id: `Compound::DRUGBANK::${drugName.trim().toUpperCase()}`,
      drug_name: drugName.trim(),
      disease_id: `Disease::MESH::${diseaseName.trim().toUpperCase()}`,
      disease_name: diseaseName.trim(),
      prediction_score: score,
      feedback: selectedRating,
      comments: comments.trim(),
      researcher_id: evaluatorName.trim() || 'clinical_evaluator',
    };

    mutation.mutate(payload);
  };

  const ratingCards = [
    {
      type: 'Plausible' as const,
      symbol: '✓',
      title: 'Plausible',
      subtitle: 'Known biological mechanism or plausible therapeutic rationale supported by targets',
      activeStyles: 'border-emerald-500 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 shadow-glow-blue',
      badgeColor: 'badge-success',
    },
    {
      type: 'Impossible' as const,
      symbol: '✕',
      title: 'Impossible',
      subtitle: 'Biologically contradictory, severe contraindication, or clinically unfeasible',
      activeStyles: 'border-red-500 bg-red-500/10 text-red-700 dark:text-red-300 shadow-card',
      badgeColor: 'badge-error',
    },
    {
      type: 'Not Sure' as const,
      symbol: '?',
      title: 'Not Sure',
      subtitle: 'Insufficient current preclinical literature or ambiguous downstream pathway modulation',
      activeStyles: 'border-amber-500 bg-amber-500/10 text-amber-700 dark:text-amber-300 shadow-card',
      badgeColor: 'badge-warning',
    },
  ];

  return (
    <PageContainer
      title="Provide Feedback"
      subtitle="Help improve the model by rating the predictions."
    >
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left Column: Main Feedback Form */}
        <div className="lg:col-span-8 space-y-6">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate('/feedback')}
            className="gap-2 -ml-2"
          >
            <ArrowLeft size={16} />
            <span>Back to Feedback Analytics</span>
          </Button>

          {/* Target Candidate Summary Card */}
          <div className="card p-6 border-sky-400/25 bg-gradient-to-r from-sky-500/10 via-white to-purple-500/10 dark:from-sky-500/5 dark:via-navy-900 dark:to-purple-500/5">
            <div className="flex items-start justify-between flex-wrap gap-4">
              <div className="space-y-1">
                <span className="text-2xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  Target Evaluation Candidate
                </span>
                <div className="flex items-center gap-3 flex-wrap">
                  <h2 className="text-2xl font-bold text-slate-900 dark:text-white">{drugName}</h2>
                  <span className="text-slate-500">for</span>
                  <h3 className="text-2xl font-bold text-pink-600 dark:text-pink-400">{diseaseName}</h3>
                </div>
              </div>

              <div className="text-right p-3 rounded-xl border border-border bg-slate-50 dark:bg-navy-950/80 min-w-[130px]">
                <span className="text-2xs text-slate-500 dark:text-slate-400 uppercase font-semibold block">Model Score</span>
                <span className="text-2xl font-mono font-bold text-sky-600 dark:text-sky-400">
                  {formatScore(score)}
                </span>
              </div>
            </div>

            {/* Editable Fields for Custom Evaluation */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-4 mt-4 border-t border-border/60 text-xs">
              <div>
                <label className="text-slate-600 dark:text-slate-400 block mb-1">Candidate Drug:</label>
                <input
                  type="text"
                  value={drugName}
                  onChange={(e) => setDrugName(e.target.value)}
                  className="input-base text-xs py-1.5"
                />
              </div>
              <div>
                <label className="text-slate-600 dark:text-slate-400 block mb-1">Target Disease:</label>
                <input
                  type="text"
                  value={diseaseName}
                  onChange={(e) => setDiseaseName(e.target.value)}
                  className="input-base text-xs py-1.5"
                />
              </div>
              <div>
                <label className="text-slate-600 dark:text-slate-400 block mb-1">Score ({formatScore(score)}):</label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.01"
                  value={score}
                  onChange={(e) => setScore(parseFloat(e.target.value))}
                  className="w-full accent-sky-500 dark:accent-sky-400 mt-2"
                />
              </div>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Three Large Cards for Voting */}
            <div>
              <label className="text-sm font-bold text-slate-800 dark:text-slate-200 block mb-3">
                Expert Feasibility Rating:
              </label>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                {ratingCards.map(({ type, symbol, title, subtitle, activeStyles }) => {
                  const isSelected = selectedRating === type;
                  return (
                    <button
                      key={type}
                      type="button"
                      onClick={() => setSelectedRating(type)}
                      className={`p-6 rounded-2xl border text-left transition-all duration-200 focus-ring flex flex-col justify-between ${
                        isSelected
                          ? activeStyles
                          : 'border-border bg-surface hover:bg-slate-50 dark:hover:bg-white/[0.04] text-slate-700 dark:text-slate-300'
                      }`}
                    >
                      <div>
                        <div className="flex items-center justify-between mb-3">
                          <span className="text-3xl font-extrabold">{symbol}</span>
                          {isSelected && (
                            <span className="text-2xs font-bold uppercase tracking-wider px-2 py-0.5 rounded-full bg-slate-900/10 dark:bg-white/10">
                              Selected
                            </span>
                          )}
                        </div>
                        <h4 className="text-lg font-bold text-slate-900 dark:text-white mb-1.5">{title}</h4>
                        <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">{subtitle}</p>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Additional Comments */}
            <div className="card p-5 space-y-3">
              <label className="text-sm font-bold text-slate-800 dark:text-slate-200 block">
                Additional Comments (Optional)
              </label>
              <textarea
                rows={4}
                value={comments}
                onChange={(e) => setComments(e.target.value)}
                placeholder="Provide mechanistic rationale, relevant PMID literature citations, clinical trial observations, or contraindication notes..."
                className="input-base text-xs resize-none"
              />
              <div className="flex items-center justify-between text-2xs text-slate-400 pt-1">
                <span>Evaluator: {evaluatorName}</span>
                <span className="text-slate-500">Uncertainty sampling weight: 1.0</span>
              </div>
            </div>

            {/* Submit Button */}
            <div className="flex items-center justify-end gap-3 pt-2">
              <Button
                type="button"
                variant="ghost"
                onClick={() => navigate('/feedback')}
              >
                Cancel
              </Button>
              <Button
                type="submit"
                variant="primary"
                size="lg"
                loading={mutation.isPending}
                className="gap-2"
              >
                <Send size={16} />
                <span>Submit Feedback</span>
              </Button>
            </div>
          </form>
        </div>

        {/* Right Column: Recent Feedback Panel */}
        <div className="lg:col-span-4 space-y-6">
          <div className="card p-5 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-border">
              <div className="flex items-center gap-2">
                <History size={16} className="text-sky-400" />
                <h3 className="text-sm font-bold text-slate-900 dark:text-white uppercase tracking-wider">
                  Recent Feedback
                </h3>
              </div>
              <span className="text-2xs text-slate-500 dark:text-slate-400">Live Queue</span>
            </div>

            {isRecentLoading ? (
              <div className="space-y-3">
                <Skeleton height={50} className="w-full" />
                <Skeleton height={50} className="w-full" />
                <Skeleton height={50} className="w-full" />
              </div>
            ) : recentList?.records && recentList.records.length > 0 ? (
              <div className="space-y-2.5">
                {recentList.records.map((r) => {
                  const variant =
                    r.feedback === 'Plausible'
                      ? 'success'
                      : r.feedback === 'Impossible'
                      ? 'error'
                      : 'warning';
                  return (
                    <div
                      key={r.id}
                      className="p-3 rounded-xl border border-border/70 bg-slate-50/70 dark:bg-white/[0.02] hover:bg-slate-100 dark:hover:bg-white/[0.04] transition-all space-y-1"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <span className="text-xs font-bold text-slate-900 dark:text-white truncate max-w-[150px]">
                          {r.drug_name}
                        </span>
                        <Badge variant={variant} className="text-2xs py-0">
                          {r.feedback}
                        </Badge>
                      </div>
                      <p className="text-2xs text-slate-600 dark:text-slate-400 truncate">
                        for {r.disease_name}
                      </p>
                      <div className="flex items-center justify-between text-2xs text-slate-500 pt-1 font-mono">
                        <span>Score: {formatScore(r.prediction_score)}</span>
                        <span>{timeAgo(r.timestamp)}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p className="text-xs text-slate-400 italic text-center py-4">
                No recent feedback recorded yet.
              </p>
            )}

            <Button
              variant="outline"
              size="sm"
              className="w-full text-xs"
              onClick={() => navigate('/feedback')}
            >
              View Analytics Dashboard ↗
            </Button>
          </div>
        </div>
      </div>
    </PageContainer>
  );
}
