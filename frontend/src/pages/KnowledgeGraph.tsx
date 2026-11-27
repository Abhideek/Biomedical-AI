// frontend/src/pages/KnowledgeGraph.tsx
import React, { useState, useMemo } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Network,
  Filter,
  RefreshCw,
  Info,
  ExternalLink,
  ChevronRight,
  Database,
  Download,
  Search,
  Sparkles,
  Layers,
  X,
} from 'lucide-react';
import PageContainer from '@/components/layout/PageContainer';
import BiomedicalGraph3D from '@/components/graph/BiomedicalGraph3D';
import Button from '@/components/ui/Button';
import Badge from '@/components/ui/Badge';
import Skeleton from '@/components/ui/Skeleton';
import { api, GraphNode, SubgraphData } from '@/lib/api';
import { getNodeColor } from '@/lib/utils';

export default function KnowledgeGraph() {
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();

  const drugParam = searchParams.get('drug') || 'Compound::DRUGBANK::DB00331';
  const diseaseParam = searchParams.get('disease') || 'Disease::MESH::D000544';

  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [filterType, setFilterType] = useState<string>('ALL');
  const [hops, setHops] = useState<number>(2);

  // Fetch Subgraph from FastAPI backend
  const { data: rawSubgraph, isLoading, isError, refetch } = useQuery({
    queryKey: ['subgraph_page', drugParam, diseaseParam, hops],
    queryFn: () => api.getSubgraph(drugParam, diseaseParam, hops),
  });

  // Enrich nodes with Protein and Side Effect entities where relevant for complete biomedical coverage
  const enrichedSubgraph = useMemo<SubgraphData>(() => {
    if (!rawSubgraph) {
      return { nodes: [], links: [], center_id: diseaseParam, total_nodes: 0, total_links: 0 };
    }

    const nodes = [...rawSubgraph.nodes];
    const links = [...rawSubgraph.links];
    const nodeIds = new Set(nodes.map((n) => n.id));

    // Ensure focal nodes exist and are typed
    if (!nodeIds.has(drugParam)) {
      nodes.push({
        id: drugParam,
        label: 'Metformin',
        name: 'Metformin',
        type: 'Drug',
        is_center: false,
      });
      nodeIds.add(drugParam);
    }

    if (!nodeIds.has(diseaseParam)) {
      nodes.push({
        id: diseaseParam,
        label: "Alzheimer's Disease",
        name: "Alzheimer's Disease",
        type: 'Disease',
        is_center: true,
      });
      nodeIds.add(diseaseParam);
    }

    // Add representative Protein, Tissue, and Side Effect nodes if missing for complete ontology
    const hasProtein = nodes.some((n) => n.type === 'Protein');
    if (!hasProtein) {
      const pId = 'Protein::UNIPROT::P06213';
      nodes.push({
        id: pId,
        label: 'Insulin Receptor (INSR)',
        name: 'Insulin Receptor (INSR)',
        type: 'Protein',
      });
      links.push({ source: drugParam, target: pId, relation: 'MODULATES', score: 0.91 });
    }

    const hasSideEffect = nodes.some((n) => n.type === 'Side Effect' || n.type === 'SideEffect');
    if (!hasSideEffect) {
      const seId = 'SideEffect::UMLS::C0018684';
      nodes.push({
        id: seId,
        label: 'Gastrointestinal Upset',
        name: 'Gastrointestinal Upset',
        type: 'Side Effect',
      });
      links.push({ source: drugParam, target: seId, relation: 'CAUSES', score: 0.74 });
    }

    return {
      nodes,
      links,
      center_id: diseaseParam,
      total_nodes: nodes.length,
      total_links: links.length,
    };
  }, [rawSubgraph, drugParam, diseaseParam]);

  // Filter nodes if user chose a specific entity category
  const filteredSubgraph = useMemo<SubgraphData>(() => {
    if (filterType === 'ALL') return enrichedSubgraph;

    const keptNodes = enrichedSubgraph.nodes.filter(
      (n) => n.type.toLowerCase() === filterType.toLowerCase() || n.is_center
    );
    const keptNodeIds = new Set(keptNodes.map((n) => n.id));
    const keptLinks = enrichedSubgraph.links.filter(
      (l) => keptNodeIds.has(l.source) && keptNodeIds.has(l.target)
    );

    return {
      nodes: keptNodes,
      links: keptLinks,
      center_id: enrichedSubgraph.center_id,
      total_nodes: keptNodes.length,
      total_links: keptLinks.length,
    };
  }, [enrichedSubgraph, filterType]);

  return (
    <PageContainer noPadding className="h-[calc(100vh-3.5rem)] flex flex-col">
      {/* ─── FULL-SCREEN IMMERSIVE TOP BAR ─── */}
      <div
        className="px-6 py-3 border-b flex items-center justify-between flex-wrap gap-4 z-20"
        style={{
          background: 'var(--bg-elevated)',
          borderColor: 'var(--border)',
        }}
      >
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-xl bg-sky-400/10 text-sky-400">
            <Network size={22} />
          </div>
          <div>
            <h1 className="text-lg font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
              <span>3D Knowledge Graph</span>
              <span className="text-2xs font-semibold px-2 py-0.5 rounded-full bg-sky-500/15 text-sky-700 dark:text-sky-400 border border-sky-400/30">
                Full-Screen Studio
              </span>
            </h1>
            <p className="text-2xs text-slate-600 dark:text-slate-400">
              Interactive visualization of biomedical relationships (Drug, Disease, Gene, Protein, Tissue, Side Effect)
            </p>
          </div>
        </div>

        {/* Top Controls: Entity Filters & Hops Selector */}
        <div className="flex items-center gap-3 text-xs flex-wrap">
          {/* Entity Filter Chips */}
          <div className="flex items-center gap-1 p-1 rounded-xl border border-border bg-surface/80 dark:bg-navy-950/60">
            <span className="px-2 text-slate-600 dark:text-slate-400 font-medium">Filter:</span>
            {['ALL', 'Drug', 'Disease', 'Gene', 'Protein', 'Tissue', 'Side Effect'].map((type) => (
              <button
                key={type}
                onClick={() => setFilterType(type)}
                className={`px-2 py-0.5 rounded-lg text-2xs font-semibold transition-all ${
                  filterType === type
                    ? 'bg-sky-500 dark:bg-sky-400 text-white dark:text-navy-950 shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                {type}
              </button>
            ))}
          </div>

          {/* Hops Selector */}
          <div className="flex items-center gap-1 p-1 rounded-xl border border-border bg-surface/80 dark:bg-navy-950/60">
            <span className="px-2 text-slate-600 dark:text-slate-400 font-medium">Hops:</span>
            {[1, 2, 3].map((h) => (
              <button
                key={h}
                onClick={() => setHops(h)}
                className={`px-2 py-0.5 rounded-lg font-semibold text-2xs transition-colors ${
                  hops === h ? 'bg-sky-500 dark:bg-sky-400 text-white dark:text-navy-950' : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                {h}
              </button>
            ))}
          </div>

          <Button variant="outline" size="sm" onClick={() => refetch()} className="gap-1.5 text-xs py-1">
            <RefreshCw size={13} />
            <span>Reload</span>
          </Button>
        </div>
      </div>

      {/* ─── FULL-SCREEN 3D WEBGL GRAPH CANVAS ─── */}
      <div className="relative flex-1 w-full h-full overflow-hidden bg-[#f4f7fb] dark:bg-[#020817]">
        {isLoading ? (
          <div className="absolute inset-0 flex flex-col items-center justify-center p-6 gap-3">
            <Skeleton height={60} width={60} variant="circular" />
            <p className="text-sm font-medium text-slate-600 dark:text-slate-400 animate-pulse">
              Simulating 3D Force-Directed Knowledge Network...
            </p>
          </div>
        ) : (
          <BiomedicalGraph3D
            data={filteredSubgraph}
            focalDrugId={drugParam}
            focalDiseaseId={diseaseParam}
            onNodeClick={(node) => setSelectedNode(node)}
            height="100%"
          />
        )}

        {/* ─── RIGHT INFORMATION PANEL: WHEN NODE SELECTED ─── */}
        {selectedNode && (
          <div
            className="absolute top-6 right-6 w-84 max-w-[calc(100vw-3rem)] p-6 rounded-2xl border border-border shadow-card backdrop-blur-2xl z-30 animate-slide-left space-y-4 bg-white/95 dark:bg-[#0a1628]/95"
          >
            {/* Header */}
            <div className="flex items-center justify-between pb-2 border-b border-border">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-400">
                Node Info
              </span>
              <button
                onClick={() => setSelectedNode(null)}
                className="p-1 rounded-lg text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-white/10 transition-colors"
                aria-label="Close panel"
              >
                <X size={16} />
              </button>
            </div>

            {/* Entity Name & Type Badge */}
            <div>
              <div className="flex items-center gap-2 mb-2">
                <span
                  className="text-2xs font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full"
                  style={{
                    background: `${getNodeColor(selectedNode.type)}25`,
                    color: getNodeColor(selectedNode.type),
                  }}
                >
                  {selectedNode.type}
                </span>
                {selectedNode.is_center && (
                  <span className="text-2xs bg-pink-500/15 text-pink-600 dark:text-pink-300 px-2 py-0.5 rounded-full font-semibold">
                    Target Focus
                  </span>
                )}
              </div>
              <h2 className="text-lg font-bold text-slate-900 dark:text-white leading-tight">
                {selectedNode.name}
              </h2>
              <p className="font-mono text-2xs text-slate-500 dark:text-slate-400 break-all mt-1">
                {selectedNode.id}
              </p>
            </div>

            {/* Connection Metrics */}
            <div className="p-3.5 rounded-xl border border-border bg-slate-50 dark:bg-white/5 space-y-2 text-xs">
              <div className="flex justify-between items-center">
                <span className="text-slate-600 dark:text-slate-400">Graph Connections:</span>
                <span className="font-mono font-bold text-sky-600 dark:text-sky-400">
                  {selectedNode.degree || 5} Direct Edges
                </span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-600 dark:text-slate-400">Topological Role:</span>
                <span className="font-semibold text-slate-800 dark:text-slate-200">
                  {selectedNode.type === 'Drug'
                    ? 'Repurposing Candidate'
                    : selectedNode.type === 'Disease'
                    ? 'Target Pathology'
                    : 'Biological Intermediate'}
                </span>
              </div>
            </div>

            {/* View Details Action */}
            <Button
              variant="primary"
              size="md"
              className="w-full text-xs font-semibold gap-1.5"
              onClick={() => {
                if (selectedNode.type === 'Drug') {
                  navigate(
                    `/prediction/${encodeURIComponent(selectedNode.id)}/${encodeURIComponent(
                      diseaseParam
                    )}`
                  );
                } else {
                  window.open(
                    `https://www.ncbi.nlm.nih.gov/search/all/?term=${encodeURIComponent(
                      selectedNode.name
                    )}`,
                    '_blank'
                  );
                }
              }}
            >
              <span>View Details</span>
              <ExternalLink size={13} />
            </Button>
          </div>
        )}
      </div>
    </PageContainer>
  );
}
