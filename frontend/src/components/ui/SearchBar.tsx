// frontend/src/components/ui/SearchBar.tsx
import React, { useState, useEffect, useRef } from 'react';
import { Search, X, Sparkles, Command } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { cn } from '@/lib/utils';
import Button from './Button';

interface SearchBarProps {
  onSearch: (query: string) => void;
  placeholder?: string;
  initialValue?: string;
  suggestions?: string[];
  className?: string;
  autoFocus?: boolean;
}

const DEFAULT_SUGGESTIONS = [
  "Alzheimer's Disease",
  "Parkinson's Disease",
  "Type 2 Diabetes",
  "Breast Cancer",
  "Rheumatoid Arthritis",
  "Non-Small Cell Lung Carcinoma",
];

export default function SearchBar({
  onSearch,
  placeholder = "Enter target disease (e.g., Alzheimer's Disease)...",
  initialValue = '',
  suggestions = DEFAULT_SUGGESTIONS,
  className,
  autoFocus = false,
}: SearchBarProps) {
  const [query, setQuery] = useState(initialValue);
  const [isFocused, setIsFocused] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    setQuery(initialValue);
  }, [initialValue]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) {
      onSearch(query.trim());
      setIsFocused(false);
      inputRef.current?.blur();
    }
  };

  const handleSelect = (item: string) => {
    setQuery(item);
    onSearch(item);
    setIsFocused(false);
  };

  const filteredSuggestions = query.trim()
    ? suggestions.filter((s) =>
        s.toLowerCase().includes(query.trim().toLowerCase())
      )
    : suggestions;

  return (
    <div className={cn('relative w-full max-w-2xl mx-auto', className)}>
      <form onSubmit={handleSubmit} className="relative z-10">
        <div
          className={cn(
            'flex items-center gap-3 px-4 py-3 rounded-2xl border transition-all duration-200 backdrop-blur-md',
            isFocused
              ? 'border-sky-400/60 shadow-glow-blue'
              : 'border-border hover:border-border-hover'
          )}
          style={{ background: 'var(--bg-elevated)' }}
        >
          <Search size={20} className="text-sky-400 shrink-0" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            autoFocus={autoFocus}
            onChange={(e) => setQuery(e.target.value)}
            onFocus={() => setIsFocused(true)}
            onBlur={() => setTimeout(() => setIsFocused(false), 200)}
            placeholder={placeholder}
            className="flex-1 bg-transparent text-sm md:text-base outline-none font-medium placeholder:text-slate-500"
            style={{ color: 'var(--text-primary)' }}
            aria-label="Search target disease or drug candidate"
          />

          {query && (
            <button
              type="button"
              onClick={() => {
                setQuery('');
                inputRef.current?.focus();
              }}
              className="p-1 rounded-full hover:bg-slate-200 dark:hover:bg-white/10 text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white transition-colors"
              aria-label="Clear search input"
            >
              <X size={16} />
            </button>
          )}

          <Button type="submit" size="sm" variant="primary" className="shrink-0">
            <Sparkles size={14} />
            <span className="hidden sm:inline">Predict</span>
          </Button>
        </div>
      </form>

      {/* Suggestion Dropdown */}
      <AnimatePresence>
        {isFocused && filteredSuggestions.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: -8, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -8, scale: 0.98 }}
            transition={{ duration: 0.15 }}
            className="absolute top-full left-0 right-0 mt-2 p-2 rounded-2xl border shadow-card z-50 overflow-hidden"
            style={{
              background: 'var(--bg-surface)',
              borderColor: 'var(--border)',
            }}
          >
            <div className="px-3 py-1.5 text-2xs font-semibold uppercase tracking-wider text-slate-500">
              Suggested Indications
            </div>
            {filteredSuggestions.map((item) => (
              <button
                key={item}
                type="button"
                onMouseDown={() => handleSelect(item)}
                className="w-full flex items-center justify-between px-3 py-2 text-sm rounded-lg text-left transition-colors hover:bg-slate-100 dark:hover:bg-white/5 group"
                style={{ color: 'var(--text-primary)' }}
              >
                <span className="font-medium group-hover:text-sky-400 transition-colors">
                  {item}
                </span>
                <span className="text-2xs text-slate-500 opacity-0 group-hover:opacity-100 transition-opacity">
                  Select ↵
                </span>
              </button>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
