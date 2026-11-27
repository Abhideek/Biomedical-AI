// frontend/src/components/graph/Graph3D.tsx
import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { GraphNode, GraphLink, SubgraphData } from '@/lib/api';
import { getNodeColor } from '@/lib/utils';
import { Maximize2, Minimize2, RotateCcw, ZoomIn, ZoomOut, Info } from 'lucide-react';
import Button from '@/components/ui/Button';

interface Graph3DProps {
  data: SubgraphData;
  onNodeClick?: (node: GraphNode) => void;
  height?: number | string;
  className?: string;
}

export default function Graph3D({
  data,
  onNodeClick,
  height = 550,
  className,
}: Graph3DProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [hoveredNode, setHoveredNode] = useState<GraphNode | null>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);

  // Three.js instances ref
  const sceneRef = useRef<THREE.Scene | null>(null);
  const rendererRef = useRef<THREE.WebGLRenderer | null>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);
  const nodeMeshesRef = useRef<Map<string, THREE.Mesh>>(new Map());

  useEffect(() => {
    if (!containerRef.current) return;
    const container = containerRef.current;
    const width = container.clientWidth || 800;
    const h = typeof height === 'number' ? height : 550;

    // 1. Scene
    const scene = new THREE.Scene();
    sceneRef.current = scene;
    scene.background = new THREE.Color(0x020817);

    // 2. Camera
    const camera = new THREE.PerspectiveCamera(60, width / h, 0.1, 1000);
    camera.position.set(0, 0, 180);
    cameraRef.current = camera;

    // 3. Renderer
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setSize(width, h);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.innerHTML = '';
    container.appendChild(renderer.domElement);
    rendererRef.current = renderer;

    // 4. Lights
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.8);
    scene.add(ambientLight);

    const pointLight = new THREE.PointLight(0x38bdf8, 2, 300);
    pointLight.position.set(50, 50, 80);
    scene.add(pointLight);

    const purpleLight = new THREE.PointLight(0xa78bfa, 2, 300);
    purpleLight.position.set(-50, -50, -80);
    scene.add(purpleLight);

    // 5. Layout Nodes in 3D Space
    const nodeMeshes = new Map<string, THREE.Mesh>();
    nodeMeshesRef.current = nodeMeshes;

    const nodePositions = new Map<string, THREE.Vector3>();
    const nodeCount = data.nodes.length;
    const radius = Math.min(80, 20 + nodeCount * 5);

    // Fibonacci sphere distribution for uniform 3D placement
    data.nodes.forEach((node, i) => {
      const phi = Math.acos(1 - (2 * (i + 0.5)) / Math.max(1, nodeCount));
      const theta = Math.PI * (1 + Math.sqrt(5)) * (i + 0.5);

      const r = node.is_center ? 0 : radius * (0.6 + 0.4 * Math.sin(i * 1.7));
      const x = r * Math.sin(phi) * Math.cos(theta);
      const y = r * Math.sin(phi) * Math.sin(theta);
      const z = r * Math.cos(phi);

      const pos = new THREE.Vector3(x, y, z);
      nodePositions.set(node.id, pos);

      // Node Sphere
      const sphereRadius = node.is_center ? 4.5 : node.type === 'Drug' || node.type === 'Disease' ? 3.5 : 2.5;
      const geometry = new THREE.SphereGeometry(sphereRadius, 24, 24);

      const colorHex = getNodeColor(node.type);
      const material = new THREE.MeshStandardMaterial({
        color: new THREE.Color(colorHex),
        emissive: new THREE.Color(colorHex),
        emissiveIntensity: node.is_center ? 0.6 : 0.25,
        roughness: 0.3,
        metalness: 0.2,
      });

      const mesh = new THREE.Mesh(geometry, material);
      mesh.position.copy(pos);
      (mesh as any).userData = { node };
      scene.add(mesh);
      nodeMeshes.set(node.id, mesh);
    });

    // 6. Links (Lines)
    const lineMaterial = new THREE.LineBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.35,
    });

    data.links.forEach((link) => {
      const srcPos = nodePositions.get(link.source);
      const tgtPos = nodePositions.get(link.target);

      if (srcPos && tgtPos) {
        const points = [srcPos, tgtPos];
        const lineGeo = new THREE.BufferGeometry().setFromPoints(points);
        const line = new THREE.Line(lineGeo, lineMaterial);
        scene.add(line);
      }
    });

    // 7. Simple Interaction Controls (Rotate & Zoom via Mouse Drag)
    let isDragging = false;
    let prevMousePos = { x: 0, y: 0 };
    let rotationSpeed = { x: 0.002, y: 0.002 };

    const onMouseDown = (e: MouseEvent) => {
      isDragging = true;
      prevMousePos = { x: e.clientX, y: e.clientY };
    };

    const onMouseMove = (e: MouseEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      const mouseX = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      const mouseY = -((e.clientY - rect.top) / rect.height) * 2 + 1;

      // Raycast for hover detection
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
        const deltaX = e.clientX - prevMousePos.x;
        const deltaY = e.clientY - prevMousePos.y;

        scene.rotation.y += deltaX * rotationSpeed.x;
        scene.rotation.x += deltaY * rotationSpeed.y;

        prevMousePos = { x: e.clientX, y: e.clientY };
      }
    };

    const onMouseUp = () => {
      isDragging = false;
    };

    const onClick = (e: MouseEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      const mouseX = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      const mouseY = -((e.clientY - rect.top) / rect.height) * 2 + 1;

      const raycaster = new THREE.Raycaster();
      raycaster.setFromCamera(new THREE.Vector2(mouseX, mouseY), camera);
      const intersects = raycaster.intersectObjects(Array.from(nodeMeshes.values()));

      if (intersects.length > 0) {
        const node = (intersects[0].object as any).userData?.node as GraphNode;
        setSelectedNode(node);
        if (onNodeClick) onNodeClick(node);
      }
    };

    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      camera.position.z = Math.max(50, Math.min(350, camera.position.z + e.deltaY * 0.15));
    };

    const domElement = renderer.domElement;
    domElement.addEventListener('mousedown', onMouseDown);
    window.addEventListener('mousemove', onMouseMove);
    window.addEventListener('mouseup', onMouseUp);
    domElement.addEventListener('click', onClick);
    domElement.addEventListener('wheel', onWheel, { passive: false });

    // 8. Animation Loop
    let animId: number;
    const animate = () => {
      animId = requestAnimationFrame(animate);
      if (!isDragging) {
        scene.rotation.y += 0.001; // gentle continuous rotation
      }
      renderer.render(scene, camera);
    };
    animate();

    // Resize observer
    const resizeObserver = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width: newW, height: newH } = entry.contentRect;
        if (newW > 0 && newH > 0) {
          camera.aspect = newW / newH;
          camera.updateProjectionMatrix();
          renderer.setSize(newW, newH);
        }
      }
    });
    resizeObserver.observe(container);

    // Teardown
    return () => {
      cancelAnimationFrame(animId);
      resizeObserver.disconnect();
      domElement.removeEventListener('mousedown', onMouseDown);
      window.removeEventListener('mousemove', onMouseMove);
      window.removeEventListener('mouseup', onMouseUp);
      domElement.removeEventListener('click', onClick);
      domElement.removeEventListener('wheel', onWheel);
      renderer.dispose();
      document.body.style.cursor = 'default';
    };
  }, [data, height]);

  const handleResetCamera = () => {
    if (cameraRef.current && sceneRef.current) {
      cameraRef.current.position.set(0, 0, 180);
      sceneRef.current.rotation.set(0, 0, 0);
    }
  };

  const handleZoom = (inOut: 'in' | 'out') => {
    if (cameraRef.current) {
      const delta = inOut === 'in' ? -25 : 25;
      cameraRef.current.position.z = Math.max(50, Math.min(350, cameraRef.current.position.z + delta));
    }
  };

  return (
    <div
      className={`relative w-full rounded-2xl overflow-hidden border border-border shadow-card ${className || ''}`}
      style={{
        background: '#020817',
        height: isFullscreen ? '100vh' : height,
        position: isFullscreen ? 'fixed' : 'relative',
        top: isFullscreen ? 0 : undefined,
        left: isFullscreen ? 0 : undefined,
        zIndex: isFullscreen ? 50 : 1,
      }}
    >
      {/* 3D Canvas Mount Point */}
      <div ref={containerRef} className="w-full h-full" />

      {/* Floating Control Toolbar */}
      <div className="absolute top-4 right-4 flex items-center gap-1.5 p-1.5 rounded-xl border border-border/60 bg-navy-950/80 backdrop-blur-md z-10">
        <button
          onClick={() => handleZoom('in')}
          className="p-1.5 rounded-lg hover:bg-white/10 text-slate-300 hover:text-white transition-colors"
          title="Zoom In"
          aria-label="Zoom in"
        >
          <ZoomIn size={16} />
        </button>
        <button
          onClick={() => handleZoom('out')}
          className="p-1.5 rounded-lg hover:bg-white/10 text-slate-300 hover:text-white transition-colors"
          title="Zoom Out"
          aria-label="Zoom out"
        >
          <ZoomOut size={16} />
        </button>
        <button
          onClick={handleResetCamera}
          className="p-1.5 rounded-lg hover:bg-white/10 text-slate-300 hover:text-white transition-colors"
          title="Reset Camera Orientation"
          aria-label="Reset camera"
        >
          <RotateCcw size={16} />
        </button>
        <button
          onClick={() => setIsFullscreen(!isFullscreen)}
          className="p-1.5 rounded-lg hover:bg-white/10 text-slate-300 hover:text-white transition-colors"
          title={isFullscreen ? 'Exit Fullscreen' : 'Fullscreen'}
          aria-label="Toggle fullscreen"
        >
          {isFullscreen ? <Minimize2 size={16} /> : <Maximize2 size={16} />}
        </button>
      </div>

      {/* Entity Legend */}
      <div className="absolute bottom-4 left-4 p-3 rounded-xl border border-border/60 bg-navy-950/85 backdrop-blur-md z-10 text-xs flex flex-wrap items-center gap-3">
        <span className="font-semibold text-slate-400">Legend:</span>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-sky-400" />
          <span className="text-slate-200">Drug</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-pink-400" />
          <span className="text-slate-200">Disease</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-purple-400" />
          <span className="text-slate-200">Gene</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-emerald-400" />
          <span className="text-slate-200">Tissue</span>
        </div>
      </div>

      {/* Hover Info Card */}
      {hoveredNode && (
        <div className="absolute top-4 left-4 p-3 rounded-xl border border-sky-400/40 bg-navy-950/90 backdrop-blur-md z-10 shadow-glow-blue max-w-xs animate-fade-in pointer-events-none">
          <div className="flex items-center justify-between gap-2 mb-1">
            <span className="text-xs font-semibold uppercase tracking-wider text-sky-400">
              {hoveredNode.type}
            </span>
            {hoveredNode.is_center && (
              <span className="text-2xs bg-pink-500/20 text-pink-300 px-1.5 py-0.5 rounded-full">
                Target Disease
              </span>
            )}
          </div>
          <p className="text-sm font-bold text-white">{hoveredNode.name}</p>
          <p className="text-2xs font-mono text-slate-400 truncate mt-0.5">{hoveredNode.id}</p>
        </div>
      )}
    </div>
  );
}
