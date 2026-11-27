// frontend/src/components/graph/BiomedicalGraph3D.tsx
import React, { useEffect, useRef, useState, useMemo, useCallback } from 'react';
import * as THREE from 'three';
import { GraphNode, GraphLink, SubgraphData } from '@/lib/api';
import { getNodeColor } from '@/lib/utils';
import { useThemeStore } from '@/store/theme';
import {
  ZoomIn,
  ZoomOut,
  RotateCcw,
  Maximize2,
  Minimize2,
  Camera,
  Play,
  Pause,
  Layers,
  Circle,
  Share2,
  Download,
} from 'lucide-react';
import Button from '@/components/ui/Button';

export interface BiomedicalGraph3DProps {
  data: SubgraphData;
  focalDrugId?: string;
  focalDiseaseId?: string;
  onNodeClick?: (node: GraphNode) => void;
  onNodeDoubleClick?: (node: GraphNode) => void;
  selectedNodeId?: string | null;
  height?: number | string;
  className?: string;
}

export type LayoutMode = 'force' | 'circular';

export default function BiomedicalGraph3D({
  data,
  focalDrugId,
  focalDiseaseId,
  onNodeClick,
  onNodeDoubleClick,
  selectedNodeId,
  height = '100%',
  className,
}: BiomedicalGraph3DProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const { theme } = useThemeStore();

  const [hoveredNode, setHoveredNode] = useState<GraphNode | null>(null);
  const [clickedNode, setClickedNode] = useState<GraphNode | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [autoRotate, setAutoRotate] = useState(true);
  const [layoutMode, setLayoutMode] = useState<LayoutMode>('force');

  // Three.js instances
  const sceneRef = useRef<THREE.Scene | null>(null);
  const rendererRef = useRef<THREE.WebGLRenderer | null>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);
  const nodeMeshesRef = useRef<Map<string, THREE.Mesh>>(new Map());
  const linkLinesRef = useRef<THREE.LineSegments | null>(null);
  const particlesRef = useRef<THREE.Points | null>(null);

  // Neighbor lookup map for fast highlight/dimming
  const neighborMap = useMemo(() => {
    const map = new Map<string, Set<string>>();
    data.nodes.forEach((n) => map.set(n.id, new Set<string>()));
    data.links.forEach((l) => {
      map.get(l.source)?.add(l.target);
      map.get(l.target)?.add(l.source);
    });
    return map;
  }, [data]);

  // Compute node degrees
  const degreeMap = useMemo(() => {
    const map = new Map<string, number>();
    data.links.forEach((l) => {
      map.set(l.source, (map.get(l.source) || 0) + 1);
      map.set(l.target, (map.get(l.target) || 0) + 1);
    });
    return map;
  }, [data]);

  // ──────────────────────────────────────────────────────────────────
  // Setup Three.js Scene, Camera, Force/Circular Layout & Interactions
  // ──────────────────────────────────────────────────────────────────
  useEffect(() => {
    if (!containerRef.current) return;
    const container = containerRef.current;
    const width = container.clientWidth || 800;
    const h = container.clientHeight || 600;

    // 1. Scene
    const scene = new THREE.Scene();
    sceneRef.current = scene;

    const isDark = theme === 'dark';
    scene.background = new THREE.Color(isDark ? 0x020817 : 0xf8fafc);

    // 2. Camera
    const camera = new THREE.PerspectiveCamera(55, width / h, 0.1, 2000);
    camera.position.set(0, 0, 220);
    cameraRef.current = camera;

    // 3. WebGL Renderer with preserveDrawingBuffer for PNG export
    const renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      preserveDrawingBuffer: true,
    });
    renderer.setSize(width, h);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.innerHTML = '';
    container.appendChild(renderer.domElement);
    rendererRef.current = renderer;

    // 4. Lighting
    const ambientLight = new THREE.AmbientLight(isDark ? 0xffffff : 0x475569, isDark ? 0.85 : 1.2);
    scene.add(ambientLight);

    const blueLight = new THREE.PointLight(0x38bdf8, 2.5, 400);
    blueLight.position.set(80, 80, 120);
    scene.add(blueLight);

    const purpleLight = new THREE.PointLight(0xa78bfa, 2.0, 400);
    purpleLight.position.set(-80, -80, -120);
    scene.add(purpleLight);

    // 5. Subtle Background Starfield / Particle Grid (Scientific Atmosphere)
    if (isDark) {
      const particleCount = 200;
      const particleGeo = new THREE.BufferGeometry();
      const particleCoords = new Float32Array(particleCount * 3);
      for (let i = 0; i < particleCount * 3; i += 3) {
        particleCoords[i] = (Math.random() - 0.5) * 600;
        particleCoords[i + 1] = (Math.random() - 0.5) * 600;
        particleCoords[i + 2] = (Math.random() - 0.5) * 600;
      }
      particleGeo.setAttribute('position', new THREE.BufferAttribute(particleCoords, 3));
      const particleMat = new THREE.PointsMaterial({
        color: 0x38bdf8,
        size: 1.5,
        transparent: true,
        opacity: 0.25,
      });
      const particles = new THREE.Points(particleGeo, particleMat);
      scene.add(particles);
      particlesRef.current = particles;
    }

    // 6. Node Layout Calculation (Deterministic 3D Force Relaxation or Circular)
    const nodeCount = data.nodes.length;
    const nodePositions = new Map<string, THREE.Vector3>();
    const nodeMeshes = new Map<string, THREE.Mesh>();
    nodeMeshesRef.current = nodeMeshes;

    const getRelationColor = (relation: string): string => {
      const rel = relation.toUpperCase();
      if (rel.includes('PREDICTED')) return '#38BDF8';
      if (rel.includes('INHIBITS') || rel.includes('DOWNREG')) return '#F43F5E';
      if (rel.includes('ACTIVATES') || rel.includes('UPREG')) return '#10B981';
      if (rel.includes('BINDS') || rel.includes('MODULATES')) return '#22D3EE';
      if (rel.includes('ENCODES')) return '#818CF8';
      if (rel.includes('PATHWAY') || rel.includes('PARTICIPATES')) return '#FB923C';
      if (rel.includes('TISSUE') || rel.includes('EXPRESSED')) return '#34D399';
      if (rel.includes('SIDE_EFFECT') || rel.includes('CONTRAINDICATED')) return '#F87171';
      if (rel.includes('INTERACTS')) return '#A78BFA';
      if (rel.includes('ASSOCIATED') || rel.includes('DYSREGULATED')) return '#F472B6';
      if (rel.includes('KEY_MECHANISTIC')) return '#FBBF24';
      return isDark ? '#60A5FA' : '#0284C7';
    };

    const makeTextSprite = (
      text: string,
      opts: {
        bg?: string;
        border?: string;
        fg?: string;
        fontSize?: number;
        scale?: number;
      } = {}
    ) => {
      const label = text.length > 26 ? `${text.slice(0, 24)}…` : text;
      const canvas = document.createElement('canvas');
      const ctx = canvas.getContext('2d');
      const fontSize = opts.fontSize ?? 26;
      canvas.width = 512;
      canvas.height = 96;
      if (ctx) {
        ctx.font = `600 ${fontSize}px Inter, system-ui, -apple-system, sans-serif`;
        const metrics = ctx.measureText(label);
        const padX = 24;
        const boxW = Math.min(490, Math.max(110, metrics.width + padX * 2));
        const boxH = fontSize + 22;
        const x = (canvas.width - boxW) / 2;
        const y = (canvas.height - boxH) / 2;

        ctx.fillStyle = opts.bg ?? (isDark ? 'rgba(6, 12, 28, 0.86)' : 'rgba(255, 255, 255, 0.92)');
        ctx.strokeStyle = opts.border ?? 'rgba(56, 189, 248, 0.55)';
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        ctx.roundRect(x, y, boxW, boxH, 12);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = opts.fg ?? (isDark ? '#F8FAFC' : '#0F172A');
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(label, canvas.width / 2, canvas.height / 2 + 1, boxW - 18);
      }
      const texture = new THREE.CanvasTexture(canvas);
      texture.needsUpdate = true;
      const mat = new THREE.SpriteMaterial({
        map: texture,
        transparent: true,
        depthWrite: false,
      });
      const sprite = new THREE.Sprite(mat);
      const s = opts.scale ?? 18;
      sprite.scale.set(s, s * (96 / 512), 1);
      return sprite;
    };

    const isPrimaryFocal = (node: (typeof data.nodes)[number]) =>
      node.id === focalDrugId || node.id === focalDiseaseId || node.is_center;

    // Initial seeded coordinates
    data.nodes.forEach((node, idx) => {
      const pos = new THREE.Vector3();
      const focal = isPrimaryFocal(node);

      if (layoutMode === 'circular') {
        const angle = (idx / Math.max(1, nodeCount)) * Math.PI * 2;
        const ringRadius = focal ? 32 : 82 + (idx % 4) * 14;
        const z = focal ? 0 : ((idx % 5) - 2) * 18;
        pos.set(Math.cos(angle) * ringRadius, Math.sin(angle) * ringRadius, z);
      } else {
        if (node.id === focalDrugId) {
          pos.set(-46, 0, 0);
        } else if (node.id === focalDiseaseId || node.is_center) {
          pos.set(46, 0, 0);
        } else {
          const phi = Math.acos(1 - (2 * (idx + 0.5)) / Math.max(1, nodeCount));
          const theta = Math.PI * (1 + Math.sqrt(5)) * (idx + 0.5);
          const r = Math.min(108, 48 + nodeCount * 1.4) * (0.72 + 0.28 * Math.sin(idx * 1.7));
          pos.set(
            r * Math.sin(phi) * Math.cos(theta),
            r * Math.sin(phi) * Math.sin(theta),
            r * Math.cos(phi)
          );
        }
      }
      nodePositions.set(node.id, pos);
    });

    // Real 3D Force-Directed Spring Relaxation for readable multi-hop separation
    if (layoutMode === 'force' && nodeCount > 3) {
      const k = Math.max(24, Math.cbrt(800000 / Math.max(4, nodeCount)));
      const disp = new Map<string, THREE.Vector3>();
      data.nodes.forEach((n) => disp.set(n.id, new THREE.Vector3()));
      const delta = new THREE.Vector3();

      for (let iter = 0; iter < 85; iter++) {
        const temp = Math.max(0.8, 12 * (1 - iter / 85));
        disp.forEach((v) => v.set(0, 0, 0));

        // Pairwise repulsion
        for (let i = 0; i < nodeCount; i++) {
          const u = data.nodes[i];
          const pu = nodePositions.get(u.id)!;
          const du = disp.get(u.id)!;
          for (let j = i + 1; j < nodeCount; j++) {
            const v = data.nodes[j];
            const pv = nodePositions.get(v.id)!;
            delta.subVectors(pu, pv);
            const distSq = Math.max(4.0, delta.lengthSq());
            const dist = Math.sqrt(distSq);
            const force = (k * k) / dist;
            delta.multiplyScalar(force / dist);
            du.add(delta);
            disp.get(v.id)!.sub(delta);
          }
        }

        // Edge attraction along graph links
        data.links.forEach((link) => {
          const pu = nodePositions.get(link.source);
          const pv = nodePositions.get(link.target);
          if (!pu || !pv) return;
          delta.subVectors(pu, pv);
          const dist = Math.max(1.0, delta.length());
          const weight = Math.max(0.6, Math.min(1.6, link.score ?? 1.0));
          const force = ((dist * dist) / k) * 0.45 * weight;
          delta.multiplyScalar(force / dist);
          disp.get(link.source)!.sub(delta);
          disp.get(link.target)!.add(delta);
        });

        // Apply bounded displacements & keep focal Drug/Disease anchored symmetrically
        data.nodes.forEach((n) => {
          const pos = nodePositions.get(n.id)!;
          const d = disp.get(n.id)!;
          if (n.id === focalDrugId) {
            pos.lerp(new THREE.Vector3(-48, 0, 0), 0.35);
            return;
          }
          if (n.id === focalDiseaseId) {
            pos.lerp(new THREE.Vector3(48, 0, 0), 0.35);
            return;
          }
          // Mild centering gravity
          d.addScaledVector(pos, -0.05);
          const dLen = d.length();
          if (dLen > 0.001) {
            pos.addScaledVector(d, Math.min(dLen, temp) / dLen);
          }
          pos.clampLength(0, 125);
        });
      }
    }

    // Create Node Spheres + Floating Labels
    data.nodes.forEach((node) => {
      const pos = nodePositions.get(node.id)!;
      const focal = isPrimaryFocal(node);
      const deg = degreeMap.get(node.id) || 1;
      const sphereRadius = focal
        ? 6.4
        : node.type === 'Pathway' || node.type === 'Side Effect'
          ? Math.max(2.9, Math.min(4.6, 2.4 + Math.log2(deg + 1)))
          : Math.max(2.6, Math.min(5.2, 2.3 + Math.log2(deg + 1)));

      const sphereGeo = new THREE.SphereGeometry(sphereRadius, 32, 32);
      const colorHex = getNodeColor(node.type);

      const sphereMat = new THREE.MeshStandardMaterial({
        color: new THREE.Color(colorHex),
        emissive: new THREE.Color(colorHex),
        emissiveIntensity: focal ? 0.78 : 0.35,
        roughness: 0.25,
        metalness: 0.2,
      });

      const mesh = new THREE.Mesh(sphereGeo, sphereMat);
      mesh.position.copy(pos);
      (mesh as any).userData = { node, defaultRadius: sphereRadius, defaultColor: colorHex };
      scene.add(mesh);
      nodeMeshes.set(node.id, mesh);

      // Show readable label above important/focal nodes and moderate-sized graphs
      if (focal || nodeCount <= 75) {
        const displayLabel = node.label || node.name || node.id;
        const labelSprite = makeTextSprite(displayLabel, {
          border: focal ? colorHex : `${colorHex}99`,
          fontSize: focal ? 28 : 22,
          scale: focal ? 26 : 18,
        });
        labelSprite.position.set(pos.x, pos.y + sphereRadius + (focal ? 5.2 : 3.6), pos.z);
        scene.add(labelSprite);
      }
    });

    // 7. Render Color-Coded Directed Links, Arrowheads & Relation Labels
    const linePositions: number[] = [];
    const lineColors: number[] = [];
    const arrowGeo = new THREE.ConeGeometry(0.95, 2.8, 10);
    const upVec = new THREE.Vector3(0, 1, 0);
    const seenRelLabelPairs = new Set<string>();
    let labeledLinksCount = 0;

    data.links.forEach((link) => {
      const src = nodePositions.get(link.source);
      const tgt = nodePositions.get(link.target);
      if (!src || !tgt) return;

      const relColor = new THREE.Color(getRelationColor(link.relation));
      linePositions.push(src.x, src.y, src.z, tgt.x, tgt.y, tgt.z);
      lineColors.push(
        relColor.r, relColor.g, relColor.b,
        relColor.r, relColor.g, relColor.b
      );

      const dir = new THREE.Vector3().subVectors(tgt, src);
      const dist = dir.length();
      if (dist > 6) {
        dir.normalize();
        // Place directional arrowhead just outside target sphere surface
        const tgtIsFocal = link.target === focalDrugId || link.target === focalDiseaseId;
        const arrowOffset = tgtIsFocal ? 7.8 : 4.8;
        const arrowPos = new THREE.Vector3().copy(tgt).addScaledVector(dir, -arrowOffset);
        const arrowMat = new THREE.MeshBasicMaterial({
          color: relColor,
          transparent: true,
          opacity: 0.88,
        });
        const arrow = new THREE.Mesh(arrowGeo, arrowMat);
        arrow.position.copy(arrowPos);
        arrow.quaternion.setFromUnitVectors(upVec, dir);
        scene.add(arrow);

        // Render edge relation badge on key / direct / non-overlapping links
        const pairKey = [link.source, link.target].sort().join('|');
        const touchesFocal =
          link.source === focalDrugId ||
          link.target === focalDrugId ||
          link.source === focalDiseaseId ||
          link.target === focalDiseaseId;
        if (!seenRelLabelPairs.has(pairKey) && (touchesFocal || labeledLinksCount < 32)) {
          seenRelLabelPairs.add(pairKey);
          labeledLinksCount++;
          const mid = new THREE.Vector3().addVectors(src, tgt).multiplyScalar(0.5);
          const relSprite = makeTextSprite(link.relation.replace(/_/g, ' '), {
            bg: isDark ? 'rgba(15, 23, 42, 0.82)' : 'rgba(241, 245, 249, 0.92)',
            border: getRelationColor(link.relation),
            fg: getRelationColor(link.relation),
            fontSize: 18,
            scale: touchesFocal ? 16 : 12.5,
          });
          relSprite.position.set(mid.x, mid.y + 1.4, mid.z);
          scene.add(relSprite);
        }
      }
    });

    const lineGeo = new THREE.BufferGeometry();
    lineGeo.setAttribute('position', new THREE.Float32BufferAttribute(linePositions, 3));
    lineGeo.setAttribute('color', new THREE.Float32BufferAttribute(lineColors, 3));
    const lineMat = new THREE.LineBasicMaterial({
      vertexColors: true,
      transparent: true,
      opacity: isDark ? 0.65 : 0.58,
    });
    const lines = new THREE.LineSegments(lineGeo, lineMat);
    scene.add(lines);
    linkLinesRef.current = lines;

    // 8. Interaction Controls: Mouse Rotate, Pan, Zoom, Hover, Click
    let isDragging = false;
    let prevMouse = { x: 0, y: 0 };
    let lastClickTime = 0;

    const onMouseDown = (e: MouseEvent) => {
      isDragging = true;
      prevMouse = { x: e.clientX, y: e.clientY };
    };

    const onMouseMove = (e: MouseEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      const mouseX = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      const mouseY = -((e.clientY - rect.top) / rect.height) * 2 + 1;

      // Raycaster for hover inspection
      const raycaster = new THREE.Raycaster();
      raycaster.setFromCamera(new THREE.Vector2(mouseX, mouseY), camera);
      const intersects = raycaster.intersectObjects(Array.from(nodeMeshes.values()));

      if (intersects.length > 0) {
        const hovered = (intersects[0].object as any).userData?.node as GraphNode;
        setHoveredNode(hovered);
        document.body.style.cursor = 'pointer';
      } else {
        setHoveredNode(null);
        document.body.style.cursor = 'default';
      }

      if (isDragging) {
        const deltaX = e.clientX - prevMouse.x;
        const deltaY = e.clientY - prevMouse.y;
        scene.rotation.y += deltaX * 0.003;
        scene.rotation.x += deltaY * 0.003;
        prevMouse = { x: e.clientX, y: e.clientY };
      }
    };

    const onMouseUp = () => {
      isDragging = false;
    };

    const onPointerClick = (e: MouseEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      const mouseX = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      const mouseY = -((e.clientY - rect.top) / rect.height) * 2 + 1;

      const raycaster = new THREE.Raycaster();
      raycaster.setFromCamera(new THREE.Vector2(mouseX, mouseY), camera);
      const intersects = raycaster.intersectObjects(Array.from(nodeMeshes.values()));

      const now = Date.now();
      const isDoubleClick = now - lastClickTime < 300;
      lastClickTime = now;

      if (intersects.length > 0) {
        const targetNode = (intersects[0].object as any).userData?.node as GraphNode;
        setClickedNode(targetNode);

        if (isDoubleClick) {
          // Double click: Smooth Zoom to Node
          const targetPos = intersects[0].object.position;
          camera.position.set(targetPos.x, targetPos.y, targetPos.z + 50);
          if (onNodeDoubleClick) onNodeDoubleClick(targetNode);
        } else {
          // Single click: Highlight node and neighbors, dim unrelated nodes
          applyHighlight(targetNode.id);
          if (onNodeClick) onNodeClick(targetNode);
        }
      } else {
        // Click background: reset dimming
        setClickedNode(null);
        resetHighlights();
      }
    };

    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      camera.position.z = Math.max(40, Math.min(450, camera.position.z + e.deltaY * 0.18));
    };

    const dom = renderer.domElement;
    dom.addEventListener('mousedown', onMouseDown);
    window.addEventListener('mousemove', onMouseMove);
    window.addEventListener('mouseup', onMouseUp);
    dom.addEventListener('click', onPointerClick);
    dom.addEventListener('wheel', onWheel, { passive: false });

    // 9. Highlight / Dim Logic
    const applyHighlight = (focusedId: string) => {
      const neighbors = neighborMap.get(focusedId) || new Set<string>();
      nodeMeshes.forEach((mesh, nid) => {
        const mat = mesh.material as THREE.MeshStandardMaterial;
        const isConnected = nid === focusedId || neighbors.has(nid);

        if (isConnected) {
          mat.opacity = 1.0;
          mat.transparent = false;
          mat.emissiveIntensity = nid === focusedId ? 0.9 : 0.45;
        } else {
          mat.opacity = 0.15;
          mat.transparent = true;
          mat.emissiveIntensity = 0.05;
        }
      });
    };

    const resetHighlights = () => {
      nodeMeshes.forEach((mesh) => {
        const mat = mesh.material as THREE.MeshStandardMaterial;
        mat.opacity = 1.0;
        mat.transparent = false;
        mat.emissiveIntensity = 0.3;
      });
    };

    // 10. Animation Loop
    let animId: number;
    const animate = () => {
      animId = requestAnimationFrame(animate);

      if (autoRotate && !isDragging) {
        scene.rotation.y += 0.0015;
      }

      if (particlesRef.current) {
        particlesRef.current.rotation.y += 0.0004;
      }

      renderer.render(scene, camera);
    };
    animate();

    // Resize
    const resizeObserver = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width: nw, height: nh } = entry.contentRect;
        if (nw > 0 && nh > 0) {
          camera.aspect = nw / nh;
          camera.updateProjectionMatrix();
          renderer.setSize(nw, nh);
        }
      }
    });
    resizeObserver.observe(container);

    return () => {
      cancelAnimationFrame(animId);
      resizeObserver.disconnect();
      dom.removeEventListener('mousedown', onMouseDown);
      window.removeEventListener('mousemove', onMouseMove);
      window.removeEventListener('mouseup', onMouseUp);
      dom.removeEventListener('click', onPointerClick);
      dom.removeEventListener('wheel', onWheel);
      renderer.dispose();
      document.body.style.cursor = 'default';
    };
  }, [data, layoutMode, autoRotate, theme, neighborMap, degreeMap, focalDrugId, focalDiseaseId]);

  // ──────────────────────────────────────────────────────────────────
  // Control Helpers
  // ──────────────────────────────────────────────────────────────────
  const handleZoom = (dir: 'in' | 'out') => {
    if (cameraRef.current) {
      const step = dir === 'in' ? -35 : 35;
      cameraRef.current.position.z = Math.max(40, Math.min(450, cameraRef.current.position.z + step));
    }
  };

  const handleReset = () => {
    if (cameraRef.current && sceneRef.current) {
      cameraRef.current.position.set(0, 0, 220);
      sceneRef.current.rotation.set(0, 0, 0);
    }
  };

  const handleExportPNG = () => {
    if (!rendererRef.current) return;
    const dataURL = rendererRef.current.domElement.toDataURL('image/png');
    const link = document.createElement('a');
    link.download = `3D_Biomedical_Knowledge_Graph_${Date.now()}.png`;
    link.href = dataURL;
    link.click();
  };

  return (
    <div
      className={`relative w-full rounded-2xl overflow-hidden border border-border shadow-card ${className || ''}`}
      style={{
        background: theme === 'dark' ? '#020817' : '#f8fafc',
        height: isFullscreen ? '100vh' : height,
        position: isFullscreen ? 'fixed' : 'relative',
        top: isFullscreen ? 0 : undefined,
        left: isFullscreen ? 0 : undefined,
        zIndex: isFullscreen ? 50 : 1,
      }}
    >
      {/* 3D WebGL Canvas */}
      <div ref={containerRef} className="w-full h-full" />

      {/* ─── TOP CONTROLS: LAYOUT TOGGLE & AUTO-ROTATE ─── */}
      <div className="absolute top-4 left-4 flex items-center gap-2 p-1.5 rounded-xl border border-border bg-white/90 dark:bg-navy-950/85 backdrop-blur-md z-10 text-xs shadow-card">
        <div className="flex items-center gap-1 bg-slate-100 dark:bg-white/5 p-0.5 rounded-lg">
          <button
            onClick={() => setLayoutMode('force')}
            className={`px-2.5 py-1 rounded-md font-semibold transition-all ${
              layoutMode === 'force' ? 'bg-sky-500 dark:bg-sky-400 text-white dark:text-navy-950 shadow-sm' : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
            }`}
          >
            Force Layout
          </button>
          <button
            onClick={() => setLayoutMode('circular')}
            className={`px-2.5 py-1 rounded-md font-semibold transition-all ${
              layoutMode === 'circular' ? 'bg-sky-500 dark:bg-sky-400 text-white dark:text-navy-950 shadow-sm' : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
            }`}
          >
            Circular Layout
          </button>
        </div>

        <button
          onClick={() => setAutoRotate(!autoRotate)}
          className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg border border-border transition-colors ${
            autoRotate ? 'text-sky-600 dark:text-sky-400 border-sky-400/40 bg-sky-500/10' : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
          }`}
          title="Toggle 3D Auto-Rotation"
        >
          {autoRotate ? <Pause size={12} /> : <Play size={12} />}
          <span>{autoRotate ? 'Rotating' : 'Paused'}</span>
        </button>
      </div>

      {/* ─── FLOATING BOTTOM/SIDE CONTROLS ─── */}
      <div className="absolute bottom-6 right-4 flex flex-col items-center gap-1.5 p-1.5 rounded-xl border border-border bg-white/90 dark:bg-navy-950/85 backdrop-blur-md z-10 shadow-card">
        <button
          onClick={() => handleZoom('in')}
          className="p-2 rounded-lg hover:bg-slate-200/70 dark:hover:bg-white/10 text-slate-700 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white transition-colors"
          title="Zoom In"
          aria-label="Zoom in"
        >
          <ZoomIn size={16} />
        </button>
        <button
          onClick={() => handleZoom('out')}
          className="p-2 rounded-lg hover:bg-slate-200/70 dark:hover:bg-white/10 text-slate-700 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white transition-colors"
          title="Zoom Out"
          aria-label="Zoom out"
        >
          <ZoomOut size={16} />
        </button>
        <button
          onClick={handleReset}
          className="p-2 rounded-lg hover:bg-slate-200/70 dark:hover:bg-white/10 text-slate-700 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white transition-colors"
          title="Reset Camera"
          aria-label="Reset camera"
        >
          <RotateCcw size={16} />
        </button>
        <button
          onClick={handleExportPNG}
          className="p-2 rounded-lg hover:bg-slate-200/70 dark:hover:bg-white/10 text-slate-700 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white transition-colors"
          title="Export as PNG Image"
          aria-label="Export PNG"
        >
          <Download size={16} />
        </button>
        <button
          onClick={() => setIsFullscreen(!isFullscreen)}
          className="p-2 rounded-lg hover:bg-slate-200/70 dark:hover:bg-white/10 text-slate-700 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white transition-colors"
          title={isFullscreen ? 'Exit Fullscreen' : 'Fullscreen'}
          aria-label="Toggle fullscreen"
        >
          {isFullscreen ? <Minimize2 size={16} /> : <Maximize2 size={16} />}
        </button>
      </div>

      {/* ─── ENTITY TYPE LEGEND ─── */}
      <div className="absolute bottom-6 left-4 p-3 rounded-xl border border-border bg-white/90 dark:bg-navy-950/85 backdrop-blur-md z-10 text-xs flex flex-wrap items-center gap-3.5 shadow-card">
        <span className="font-semibold text-slate-600 dark:text-slate-400">Legend:</span>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full" style={{ background: getNodeColor('Drug'), boxShadow: '0 0 6px #38bdf8' }} />
          <span className="text-slate-800 dark:text-slate-200">Drug</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full" style={{ background: getNodeColor('Disease'), boxShadow: '0 0 6px #f472b6' }} />
          <span className="text-slate-800 dark:text-slate-200">Disease</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full" style={{ background: getNodeColor('Gene'), boxShadow: '0 0 6px #a78bfa' }} />
          <span className="text-slate-800 dark:text-slate-200">Gene</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full" style={{ background: getNodeColor('Protein'), boxShadow: '0 0 6px #818cf8' }} />
          <span className="text-slate-800 dark:text-slate-200">Protein</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full" style={{ background: getNodeColor('Tissue'), boxShadow: '0 0 6px #34d399' }} />
          <span className="text-slate-800 dark:text-slate-200">Tissue</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full" style={{ background: getNodeColor('Side Effect'), boxShadow: '0 0 6px #f87171' }} />
          <span className="text-slate-800 dark:text-slate-200">Side Effect</span>
        </div>
      </div>

      {/* ─── HOVER TOOLTIP WITH RELATIONSHIPS ─── */}
      {hoveredNode && (
        <div className="absolute top-16 left-4 p-3 rounded-xl border border-sky-400/40 bg-white/95 dark:bg-navy-950/95 backdrop-blur-md z-20 shadow-glow-blue max-w-sm animate-fade-in pointer-events-none">
          <div className="flex items-center justify-between gap-2 mb-1">
            <span
              className="text-2xs font-bold uppercase tracking-wider px-2 py-0.5 rounded-full"
              style={{
                background: `${getNodeColor(hoveredNode.type)}20`,
                color: getNodeColor(hoveredNode.type),
              }}
            >
              {hoveredNode.type}
            </span>
            <span className="text-2xs text-slate-600 dark:text-slate-400 font-mono">
              {degreeMap.get(hoveredNode.id) || 0} relations
            </span>
          </div>
          <p className="text-sm font-bold text-slate-900 dark:text-white">{hoveredNode.name}</p>
          <p className="text-2xs font-mono text-slate-500 dark:text-slate-400 truncate mt-0.5">{hoveredNode.id}</p>
          {(() => {
            const nodeNameMap = new Map(data.nodes.map((n) => [n.id, n.name || n.label || n.id]));
            const relatedLinks = data.links
              .filter((l) => l.source === hoveredNode.id || l.target === hoveredNode.id)
              .slice(0, 5);
            if (relatedLinks.length === 0) return null;
            return (
              <div className="mt-2 pt-2 border-t border-border/70 space-y-1 text-2xs">
                {relatedLinks.map((lnk, i) => {
                  const outgoing = lnk.source === hoveredNode.id;
                  const peer = nodeNameMap.get(outgoing ? lnk.target : lnk.source) || (outgoing ? lnk.target : lnk.source);
                  return (
                    <div key={`${lnk.source}-${lnk.relation}-${lnk.target}-${i}`} className="flex items-center gap-1.5 text-slate-700 dark:text-slate-300 truncate">
                      <span className="font-mono text-sky-600 dark:text-sky-400 shrink-0">{outgoing ? '→' : '←'} {lnk.relation}</span>
                      <span className="truncate text-slate-900 dark:text-slate-200">{peer}</span>
                    </div>
                  );
                })}
              </div>
            );
          })()}
        </div>
      )}
    </div>
  );
}
