// frontend/src/App.tsx
import React, { useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import Sidebar from '@/components/layout/Sidebar';
import TopBar from '@/components/layout/TopBar';
import MobileNav from '@/components/layout/MobileNav';
import BiomedicalToaster from '@/components/ui/Toast';

// Pages
import Dashboard from '@/pages/Dashboard';
import Results from '@/pages/Results';
import PredictionDetail from '@/pages/PredictionDetail';
import KnowledgeGraph from '@/pages/KnowledgeGraph';
import FeedbackAnalytics from '@/pages/FeedbackAnalytics';
import NewFeedback from '@/pages/NewFeedback';
import About from '@/pages/About';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      staleTime: 60 * 1000, // 1 minute
      retry: 1,
    },
  },
});

export default function App() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div className="min-h-screen flex flex-col md:flex-row text-text-primary selection:bg-sky-500/30 selection:text-sky-600 dark:selection:text-sky-300" style={{ background: 'var(--bg-base)' }}>
          {/* Fixed Left Sidebar (Desktop & Tablet) */}
          <Sidebar
            collapsed={sidebarCollapsed}
            onToggle={() => setSidebarCollapsed(!sidebarCollapsed)}
          />

          {/* Main Area */}
          <div
            className={`flex-1 flex flex-col min-w-0 transition-all duration-300 pb-16 md:pb-0 ${
              sidebarCollapsed ? 'md:ml-[68px]' : 'md:ml-[240px]'
            }`}
          >
            {/* Top Bar Header */}
            <TopBar sidebarCollapsed={sidebarCollapsed} />

            {/* Viewport Routes */}
            <div className="flex-1">
              <Routes>
                <Route path="/" element={<Dashboard />} />
                <Route path="/results" element={<Results />} />
                <Route path="/prediction/:drugId/:diseaseId" element={<PredictionDetail />} />
                <Route path="/graph" element={<KnowledgeGraph />} />
                <Route path="/feedback" element={<FeedbackAnalytics />} />
                <Route path="/feedback/new" element={<NewFeedback />} />
                <Route path="/about" element={<About />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </div>
          </div>

          {/* Mobile Bottom Navigation (Smartphones) */}
          <MobileNav />

          {/* Global Toast Notifications */}
          <BiomedicalToaster />
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
