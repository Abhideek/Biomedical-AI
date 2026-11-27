// frontend/src/components/graph/HeroGraphVisual.tsx
import React, { useEffect, useRef } from 'react';
import * as THREE from 'three';

export default function HeroGraphVisual() {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!containerRef.current) return;
    const container = containerRef.current;
    const width = container.clientWidth || 450;
    const height = container.clientHeight || 400;

    // 1. Scene & Camera
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(50, width / height, 0.1, 1000);
    camera.position.set(0, 0, 140);

    // 2. Renderer
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    // 3. Lighting
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.7);
    scene.add(ambientLight);

    const blueLight = new THREE.PointLight(0x38bdf8, 3, 200);
    blueLight.position.set(60, 40, 60);
    scene.add(blueLight);

    const purpleLight = new THREE.PointLight(0xa78bfa, 2.5, 200);
    purpleLight.position.set(-60, -40, -40);
    scene.add(purpleLight);

    // 4. Molecular Nodes & Knowledge Topology
    const nodesGroup = new THREE.Group();
    scene.add(nodesGroup);

    const nodeCount = 38;
    const radius = 48;
    const positions: THREE.Vector3[] = [];
    const colors = [0x38bdf8, 0xa78bfa, 0x34d399, 0xf472b6, 0x60a5fa];

    // Spherical Fibonacci distribution
    for (let i = 0; i < nodeCount; i++) {
      const phi = Math.acos(1 - (2 * (i + 0.5)) / nodeCount);
      const theta = Math.PI * (1 + Math.sqrt(5)) * (i + 0.5);

      const r = radius * (0.8 + 0.3 * Math.sin(i * 1.5));
      const x = r * Math.sin(phi) * Math.cos(theta);
      const y = r * Math.sin(phi) * Math.sin(theta);
      const z = r * Math.cos(phi);

      const pos = new THREE.Vector3(x, y, z);
      positions.push(pos);

      // Node mesh
      const isCore = i % 7 === 0;
      const sphereGeo = new THREE.SphereGeometry(isCore ? 3.4 : 2.0, 16, 16);
      const col = colors[i % colors.length];
      const mat = new THREE.MeshStandardMaterial({
        color: col,
        emissive: col,
        emissiveIntensity: isCore ? 0.7 : 0.35,
        roughness: 0.2,
        metalness: 0.3,
      });

      const mesh = new THREE.Mesh(sphereGeo, mat);
      mesh.position.copy(pos);
      nodesGroup.add(mesh);
    }

    // 5. Connective Edges
    const lineMat = new THREE.LineBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.25,
    });

    const linesGroup = new THREE.Group();
    nodesGroup.add(linesGroup);

    for (let i = 0; i < positions.length; i++) {
      for (let j = i + 1; j < positions.length; j++) {
        const dist = positions[i].distanceTo(positions[j]);
        if (dist < 34) {
          const lineGeo = new THREE.BufferGeometry().setFromPoints([positions[i], positions[j]]);
          const line = new THREE.Line(lineGeo, lineMat);
          linesGroup.add(line);
        }
      }
    }

    // 6. Subtle Outer Halo Ring
    const ringGeo = new THREE.TorusGeometry(58, 0.4, 16, 100);
    const ringMat = new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.2,
    });
    const ring = new THREE.Mesh(ringGeo, ringMat);
    ring.rotation.x = Math.PI / 3;
    scene.add(ring);

    // 7. Mouse interaction
    let mouseX = 0;
    let mouseY = 0;
    const handleMouseMove = (e: MouseEvent) => {
      const rect = container.getBoundingClientRect();
      mouseX = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      mouseY = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    };
    window.addEventListener('mousemove', handleMouseMove);

    // 8. Animation loop
    let animId: number;
    let time = 0;
    const animate = () => {
      animId = requestAnimationFrame(animate);
      time += 0.01;

      // Gentle floating rotation
      nodesGroup.rotation.y += 0.003;
      nodesGroup.rotation.x = Math.sin(time * 0.5) * 0.15 + mouseY * 0.2;
      nodesGroup.rotation.z = Math.cos(time * 0.3) * 0.1 + mouseX * 0.2;

      ring.rotation.z += 0.002;

      renderer.render(scene, camera);
    };
    animate();

    // Resize
    const resizeObserver = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width: w, height: h } = entry.contentRect;
        if (w > 0 && h > 0) {
          camera.aspect = w / h;
          camera.updateProjectionMatrix();
          renderer.setSize(w, h);
        }
      }
    });
    resizeObserver.observe(container);

    return () => {
      cancelAnimationFrame(animId);
      resizeObserver.disconnect();
      window.removeEventListener('mousemove', handleMouseMove);
      renderer.dispose();
    };
  }, []);

  return (
    <div className="relative w-full h-[360px] sm:h-[420px] flex items-center justify-center pointer-events-none select-none">
      {/* Glow Backdrop */}
      <div className="absolute w-72 h-72 rounded-full bg-sky-500/15 blur-3xl pointer-events-none" />
      <div className="absolute w-60 h-60 rounded-full bg-purple-500/15 blur-3xl pointer-events-none" />

      {/* Canvas */}
      <div ref={containerRef} className="w-full h-full relative z-10" />
    </div>
  );
}
