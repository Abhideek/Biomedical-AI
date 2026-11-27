// frontend/src/pages/About.tsx
import React from 'react';
import {
  Network,
  Layers,
  ShieldCheck,
  Clock,
  Cpu,
  Activity,
  AlertTriangle,
  Database,
  ExternalLink,
  Server,
  Code2,
  Box,
  Binary,
} from 'lucide-react';
import PageContainer from '@/components/layout/PageContainer';
import Badge from '@/components/ui/Badge';

export default function About() {
  const featureCards = [
    {
      title: 'Knowledge Graph',
      desc: 'Unified biomedical topology combining DrugBank, SIDER, STRING, CTD, GTEx, Human Protein Atlas, PubMed, and ClinicalTrials.gov into multi-relational graphs.',
      icon: Network,
      color: 'text-sky-400',
      bgColor: 'bg-sky-400/10',
      borderColor: 'border-sky-400/20',
    },
    {
      title: 'Graph ML Models',
      desc: 'ComplEx relational knowledge graph embeddings and 2–3 layer Relational Graph Convolutional Networks (RGCN) with DistMult link prediction scoring.',
      icon: Layers,
      color: 'text-purple-400',
      bgColor: 'bg-purple-400/10',
      borderColor: 'border-purple-400/20',
    },
    {
      title: 'Safety & Survival Analysis',
      desc: 'Automated SIDER contraindication checking with severe penalty score filtering alongside Cox Proportional Hazards milestone duration modeling.',
      icon: ShieldCheck,
      color: 'text-emerald-400',
      bgColor: 'bg-emerald-400/10',
      borderColor: 'border-emerald-400/20',
    },
    {
      title: 'LLM-Powered Evidence',
      desc: 'Grounded retrieval-augmented generation utilizing local Phi-3 mini (Ollama) to synthesize PubMed evidence without hallucinating citations.',
      icon: Cpu,
      color: 'text-pink-400',
      bgColor: 'bg-pink-400/10',
      borderColor: 'border-pink-400/20',
    },
    {
      title: '3D Visualization',
      desc: 'Full-screen WebGL force-directed interactive knowledge graph studio featuring multi-hop neighborhood exploration and degree-weighted rendering.',
      icon: Binary,
      color: 'text-amber-400',
      bgColor: 'bg-amber-400/10',
      borderColor: 'border-amber-400/20',
    },
    {
      title: 'Active Learning',
      desc: 'Human-in-the-loop expert validation loop with uncertainty sampling to collect clinical feedback and trigger automated model weight updates.',
      icon: Activity,
      color: 'text-cyan-400',
      bgColor: 'bg-cyan-400/10',
      borderColor: 'border-cyan-400/20',
    },
  ];

  const techStack = [
    { name: 'Python', role: 'Scientific computing, PyTorch & graph algorithms', icon: Code2 },
    { name: 'FastAPI', role: 'High-performance asynchronous REST API backend', icon: Server },
    { name: 'React', role: 'Modern TypeScript frontend with Vite & Tailwind CSS', icon: Code2 },
    { name: 'Neo4j', role: 'Enterprise graph database with APOC plugin', icon: Database },
    { name: 'Ollama', role: 'Local and private LLM container runtime', icon: Box },
    { name: 'Phi-3 mini', role: 'Official biomedical literature synthesis model', icon: Cpu },
    { name: 'Docker', role: 'Containerized orchestration and reproducibility', icon: Box },
  ];

  return (
    <PageContainer
      title="About This Project"
      subtitle="AI-driven drug repurposing for a healthier tomorrow."
    >
      {/* ─── RESEARCH DISCLAIMER BANNER ─── */}
      <div className="card mb-8 border-amber-500/30 bg-amber-500/5 p-5">
        <div className="flex items-start gap-3">
          <AlertTriangle size={20} className="text-amber-400 shrink-0 mt-0.5" />
          <div className="text-xs space-y-1">
            <h3 className="font-bold text-amber-700 dark:text-amber-300 uppercase tracking-wider">
              Preclinical Research Platform
            </h3>
            <p className="text-slate-600 dark:text-slate-300 leading-relaxed">
              This system is an academic and translational research platform designed for candidate
              identification, mechanism exploration, and literature synthesis. It does NOT provide clinical
              treatment advice or replace clinical trials. Independent experimental validation is strictly
              required before investigating therapeutic applications.
            </p>
          </div>
        </div>
      </div>

      {/* ─── SIX CORE FEATURE CARDS ─── */}
      <div className="mb-12">
        <h2 className="text-xl font-bold text-slate-900 dark:text-white mb-6">Core System Architecture</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {featureCards.map((c) => {
            const Icon = c.icon;
            return (
              <div
                key={c.title}
                className={`card p-6 flex flex-col justify-between border ${c.borderColor}`}
              >
                <div>
                  <div className="flex items-center justify-between mb-4">
                    <div className={`p-3 rounded-xl ${c.bgColor} ${c.color}`}>
                      <Icon size={22} />
                    </div>
                    <span className="text-2xs font-semibold px-2 py-0.5 rounded-full bg-slate-100 dark:bg-white/5 text-slate-600 dark:text-slate-400">
                      Feature
                    </span>
                  </div>
                  <h3 className="text-base font-bold text-slate-900 dark:text-white mb-2">{c.title}</h3>
                  <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">{c.desc}</p>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* ─── TECH STACK SECTION ─── */}
      <div className="mb-12">
        <h2 className="text-xl font-bold text-slate-900 dark:text-white mb-6">Technology Stack</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {techStack.map((tech) => {
            const Icon = tech.icon;
            return (
              <div
                key={tech.name}
                className="card p-5 border border-border/80 bg-slate-50/70 dark:bg-white/[0.02] flex items-start gap-3.5"
              >
                <div className="p-2.5 rounded-xl bg-sky-500/10 text-sky-600 dark:text-sky-400 shrink-0">
                  <Icon size={20} />
                </div>
                <div>
                  <h4 className="text-sm font-bold text-slate-900 dark:text-white">{tech.name}</h4>
                  <p className="text-2xs text-slate-600 dark:text-slate-400 mt-1 leading-snug">{tech.role}</p>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* ─── LLM TRANSPARENCY & STRICT PHI-3 REQUIREMENT ─── */}
      <div className="card p-6 border-purple-500/30 bg-purple-500/5">
        <div className="flex items-start gap-4">
          <div className="p-3 rounded-xl bg-purple-500/15 text-purple-600 dark:text-purple-400 shrink-0">
            <Cpu size={26} />
          </div>
          <div className="space-y-2">
            <div className="flex items-center gap-2">
              <h3 className="text-base font-bold text-purple-700 dark:text-purple-300">
                Language Model Governance: Phi-3 mini (Ollama)
              </h3>
              <Badge variant="info">Local Only</Badge>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
              This platform exclusively utilizes <strong>Phi-3 mini (phi3:mini)</strong> hosted locally
              via Ollama for literature summarization. In accordance with clinical AI governance standards,
              all candidate ranking and drug-disease link predictions are performed deterministically by graph
              convolutional networks and Cox survival models. When LLM mode is disabled, all prediction,
              safety, and survival pipelines continue to function without interruption.
            </p>
          </div>
        </div>
      </div>
    </PageContainer>
  );
}
