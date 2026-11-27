// frontend/src/components/feedback/FeedbackButtons.tsx
import React, { useState } from 'react';
import { ThumbsUp, ThumbsDown, HelpCircle, Check, Loader2 } from 'lucide-react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api, FeedbackPayload } from '@/lib/api';
import { notify } from '@/components/ui/Toast';
import { cn } from '@/lib/utils';

export interface FeedbackButtonsProps {
  drugId: string;
  drugName: string;
  diseaseId: string;
  diseaseName: string;
  predictionScore: number;
  onSubmitted?: (rating: 'Plausible' | 'Impossible' | 'Not Sure') => void;
  className?: string;
  size?: 'sm' | 'md' | 'lg';
}

export default function FeedbackButtons({
  drugId,
  drugName,
  diseaseId,
  diseaseName,
  predictionScore,
  onSubmitted,
  className,
  size = 'md',
}: FeedbackButtonsProps) {
  const queryClient = useQueryClient();
  const [submittedRating, setSubmittedRating] = useState<'Plausible' | 'Impossible' | 'Not Sure' | null>(null);

  const mutation = useMutation({
    mutationFn: (payload: FeedbackPayload) => api.submitFeedback(payload),
    onSuccess: (_, variables) => {
      setSubmittedRating(variables.feedback);
      notify.success(`Recorded as ${variables.feedback}! Model queue updated.`);
      queryClient.invalidateQueries({ queryKey: ['feedbackStats'] });
      queryClient.invalidateQueries({ queryKey: ['feedbackList'] });
      if (onSubmitted) onSubmitted(variables.feedback);
    },
    onError: (err: Error) => {
      notify.error(`Failed to record feedback: ${err.message}`);
    },
  });

  const handleVote = (rating: 'Plausible' | 'Impossible' | 'Not Sure') => {
    if (submittedRating || mutation.isPending) return;

    mutation.mutate({
      drug_id: drugId,
      drug_name: drugName,
      disease_id: diseaseId,
      disease_name: diseaseName,
      prediction_score: predictionScore,
      feedback: rating,
      researcher_id: 'active_evaluator',
    });
  };

  const isSmall = size === 'sm';
  const isLarge = size === 'lg';

  const options: Array<{
    rating: 'Plausible' | 'Impossible' | 'Not Sure';
    label: string;
    icon: typeof ThumbsUp;
    activeColor: string;
    hoverColor: string;
    borderGlow: string;
  }> = [
    {
      rating: 'Plausible',
      label: 'Plausible',
      icon: ThumbsUp,
      activeColor: 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/50 shadow-emerald-500/10',
      hoverColor: 'hover:bg-emerald-500/10 hover:border-emerald-500/30 hover:text-emerald-700 dark:hover:text-emerald-300',
      borderGlow: '0 0 16px rgba(52,211,153,0.2)',
    },
    {
      rating: 'Impossible',
      label: 'Impossible',
      icon: ThumbsDown,
      activeColor: 'bg-red-500/15 text-red-700 dark:text-red-300 border-red-500/50 shadow-red-500/10',
      hoverColor: 'hover:bg-red-500/10 hover:border-red-500/30 hover:text-red-700 dark:hover:text-red-300',
      borderGlow: '0 0 16px rgba(248,113,113,0.2)',
    },
    {
      rating: 'Not Sure',
      label: 'Not Sure',
      icon: HelpCircle,
      activeColor: 'bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/50 shadow-amber-500/10',
      hoverColor: 'hover:bg-amber-500/10 hover:border-amber-500/30 hover:text-amber-700 dark:hover:text-amber-300',
      borderGlow: '0 0 16px rgba(251,191,36,0.2)',
    },
  ];

  return (
    <div className={cn('flex items-center gap-2 flex-wrap', className)} role="group" aria-label="Candidate validation options">
      {options.map(({ rating, label, icon: Icon, activeColor, hoverColor, borderGlow }) => {
        const isSelected = submittedRating === rating;
        const isDisabled = Boolean(submittedRating) || mutation.isPending;

        return (
          <button
            key={rating}
            type="button"
            disabled={isDisabled}
            onClick={() => handleVote(rating)}
            style={isSelected ? { boxShadow: borderGlow } : undefined}
            className={cn(
              'relative inline-flex items-center justify-center font-semibold rounded-xl border transition-all duration-200 focus-ring',
              isSmall && 'px-2.5 py-1 text-xs gap-1.5',
              !isSmall && !isLarge && 'px-3.5 py-2 text-xs gap-2',
              isLarge && 'px-5 py-3 text-sm gap-2.5',
              isSelected
                ? activeColor
                : isDisabled
                ? 'opacity-40 border-border text-slate-500 cursor-not-allowed'
                : `border-border text-slate-700 dark:text-slate-300 bg-slate-100/80 dark:bg-white/5 ${hoverColor}`
            )}
            title={`Mark indication as ${label}`}
          >
            {mutation.isPending && mutation.variables?.feedback === rating ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin text-sky-400" />
            ) : isSelected ? (
              <Check className="w-3.5 h-3.5" />
            ) : (
              <Icon className={cn(isSmall ? 'w-3 h-3' : 'w-4 h-4')} />
            )}
            <span>{isSelected ? `Rated: ${label}` : label}</span>
          </button>
        );
      })}
    </div>
  );
}
