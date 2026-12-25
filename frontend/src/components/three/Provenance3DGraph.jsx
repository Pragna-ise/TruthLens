import React, { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { useReducedMotion } from 'framer-motion';
import { Box, RotateCcw } from 'lucide-react';

/**
 * TruthLens 2.8 Interactive 3D Provenance Explorer (Information DNA)
 * ------------------------------------------------------------------
 * Renders genuine Three.js WebGL interactive 3D publisher & article nodes
 * positioned along publication-time progression (X-axis), with directional
 * propagation paths, animated pulses, drag-orbit, scroll-zoom, raycast click
 * selection, full GPU resource disposal, `prefers-reduced-motion` static mode,
 * and automatic 2D accessible fallback when WebGL is unavailable.
 *
 * NEVER fabricates relationships absent from the stored DNA record.
 */

const NODE_ROLE_COLORS = {
  confirmed_original_source: '#10b981',
  earliest_discovered_report: '#3b82f6',
  syndicated_report: '#f59e0b',
  independent_reporting: '#06b6d4',
  cross_lingual_connection: '#8b5cf6',
  unestablished_origin: '#ef4444',
};

function classifyNodeRole(node, originStatus) {
  if (node.is_earliest || node.role === 'earliest_discovered_report') {
    if (originStatus === 'confirmed_original_source') return 'confirmed_original_source';
    if (originStatus === 'ORIGIN_NOT_ESTABLISHED') return 'unestablished_origin';
    return 'earliest_discovered_report';
  }
  if (node.is_syndicated || /syndicat|agency|duplicate|same_parent/i.test(node.relationship_type || '')) {
    return 'syndicated_report';
  }
  if ((node.language || '').toLowerCase() === 'kn' || (node.language || '').toLowerCase() === 'mixed') {
    return 'cross_lingual_connection';
  }
  return 'independent_reporting';
}

export default function Provenance3DGraph({ dnaRecord, onSelectNode }) {
  const containerRef = useRef(null);
  const reduced = useReducedMotion();
  const [webglFailed, setWebglFailed] = useState(false);
  const [selectedNode, setSelectedNode] = useState(null);
  const [resetTick, setResetTick] = useState(0);

  const { nodes, edges } = useMemo(() => {
    if (!dnaRecord) return { nodes: [], edges: [] };
    const rawNodes = dnaRecord.nodes || dnaRecord.timeline || dnaRecord.articles || [];
    const rawEdges = dnaRecord.edges || dnaRecord.relationships || [];
    const originStatus = dnaRecord.origin_status || 'ORIGIN_NOT_ESTABLISHED';

    const mappedNodes = rawNodes.slice(0, 24).map((n, idx) => {
      const role = classifyNodeRole(n, originStatus);
      return {
        id: n.id || n.article_id || `node-${idx}`,
        label: n.publisher || n.label || `Source ${idx + 1}`,
        title: n.title || n.headline || '',
        language: n.language || 'en',
        published_at: n.published_at || n.timestamp || 'Unknown',
        role,
        color: NODE_ROLE_COLORS[role] || '#3b82f6',
        raw: n,
      };
    });

    const nodeIndex = new Map(mappedNodes.map((n, i) => [n.id, i]));
    const mappedEdges = rawEdges
      .map((e) => {
        const s = nodeIndex.get(e.source || e.source_id || e.from_id);
        const t = nodeIndex.get(e.target || e.target_id || e.to_id);
        if (s === undefined || t === undefined || s === t) return null;
        return {
          from: s,
          to: t,
          type: e.relationship_type || e.type || 'related',
          color: /syndicat|agency|copy|same_parent/i.test(e.relationship_type || '') ? '#f59e0b' : '#3b82f6',
        };
      })
      .filter(Boolean);

    return { nodes: mappedNodes, edges: mappedEdges };
  }, [dnaRecord]);

  useEffect(() => {
    if (!nodes.length || webglFailed) return undefined;
    const el = containerRef.current;
    if (!el) return undefined;

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'low-power' });
    } catch {
      setWebglFailed(true);
      return undefined;
    }

    const width = el.clientWidth || 640;
    const height = 340;
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    el.innerHTML = '';
    el.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(46, width / height, 0.1, 100);

    // Camera orbit spherical coordinates
    let theta = 0.25;
    let phi = 1.25;
    let radius = 14.5;
    const updateCamera = () => {
      camera.position.set(
        radius * Math.sin(phi) * Math.sin(theta),
        radius * Math.cos(phi),
        radius * Math.sin(phi) * Math.cos(theta)
      );
      camera.lookAt(0, 0, 0);
    };
    updateCamera();

    // Lighting
    scene.add(new THREE.AmbientLight(0xdbeafe, 0.8));
    const dirLight = new THREE.DirectionalLight(0xffffff, 0.9);
    dirLight.position.set(8, 12, 10);
    scene.add(dirLight);

    // Subtle time-axis reference grid
    const grid = new THREE.GridHelper(18, 12, 0x1e3a8a, 0x172554);
    grid.position.y = -2.6;
    scene.add(grid);

    // Place nodes along X = publication-time progression, Y/Z = role/path spacing
    const disposables = [];
    const meshes = [];
    const positions = [];
    const spanX = Math.min(12, Math.max(5, nodes.length * 1.4));

    nodes.forEach((n, idx) => {
      const frac = nodes.length > 1 ? idx / (nodes.length - 1) : 0.5;
      const x = (frac - 0.5) * spanX;
      const y = n.role === 'confirmed_original_source' || n.role === 'earliest_discovered_report' ? 1.4 : ((idx % 3) - 1) * 1.35;
      const z = ((idx % 4) - 1.5) * 1.3;
      const pos = new THREE.Vector3(x, y, z);
      positions.push(pos);

      const geom = new THREE.SphereGeometry(idx === 0 ? 0.56 : 0.4, 24, 24);
      const mat = new THREE.MeshStandardMaterial({
        color: new THREE.Color(n.color),
        emissive: new THREE.Color(n.color),
        emissiveIntensity: 0.28,
        roughness: 0.35,
        metalness: 0.15,
      });
      const mesh = new THREE.Mesh(geom, mat);
      mesh.position.copy(pos);
      mesh.userData = { node: n };
      scene.add(mesh);
      meshes.push(mesh);
      disposables.push(geom, mat);
    });

    // Real DB edges + animated propagation pulses
    const pulses = [];
    edges.forEach((edge) => {
      const p1 = positions[edge.from];
      const p2 = positions[edge.to];
      if (!p1 || !p2) return;
      const lineGeom = new THREE.BufferGeometry().setFromPoints([p1, p2]);
      const lineMat = new THREE.LineBasicMaterial({ color: new THREE.Color(edge.color), transparent: true, opacity: 0.72 });
      const line = new THREE.Line(lineGeom, lineMat);
      scene.add(line);
      disposables.push(lineGeom, lineMat);

      if (!reduced) {
        const pGeom = new THREE.SphereGeometry(0.11, 10, 10);
        const pMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
        const pMesh = new THREE.Mesh(pGeom, pMat);
        scene.add(pMesh);
        pulses.push({ mesh: pMesh, p1, p2, offset: Math.random() });
        disposables.push(pGeom, pMat);
      }
    });

    // Pointer orbit + wheel zoom + click raycasting
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    let dragging = false;
    let moved = false;
    let lastX = 0;
    let lastY = 0;

    const onDown = (e) => {
      dragging = true;
      moved = false;
      lastX = e.clientX;
      lastY = e.clientY;
    };
    const onMove = (e) => {
      if (!dragging) return;
      const dx = e.clientX - lastX;
      const dy = e.clientY - lastY;
      if (Math.abs(dx) > 2 || Math.abs(dy) > 2) moved = true;
      theta -= dx * 0.008;
      phi = Math.max(0.35, Math.min(2.6, phi - dy * 0.008));
      lastX = e.clientX;
      lastY = e.clientY;
      updateCamera();
      renderer.render(scene, camera);
    };
    const onUp = (e) => {
      if (!moved && dragging) {
        const rect = renderer.domElement.getBoundingClientRect();
        pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
        pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
        raycaster.setFromCamera(pointer, camera);
        const hits = raycaster.intersectObjects(meshes);
        if (hits.length > 0) {
          const picked = hits[0].object.userData.node;
          setSelectedNode(picked);
          if (onSelectNode) onSelectNode(picked);
        }
      }
      dragging = false;
    };
    const onWheel = (e) => {
      e.preventDefault();
      radius = Math.max(6, Math.min(26, radius + e.deltaY * 0.01));
      updateCamera();
      renderer.render(scene, camera);
    };

    const dom = renderer.domElement;
    dom.style.cursor = 'grab';
    dom.addEventListener('pointerdown', onDown);
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
    dom.addEventListener('wheel', onWheel, { passive: false });

    let rafId = 0;
    const clock = new THREE.Clock();
    const animate = () => {
      const elapsed = clock.getElapsedTime();
      if (!reduced) {
        pulses.forEach((p) => {
          const t = (elapsed * 0.42 + p.offset) % 1;
          p.mesh.position.lerpVectors(p.p1, p.p2, t);
        });
        if (!dragging) {
          theta += 0.0018;
          updateCamera();
        }
      }
      renderer.render(scene, camera);
      if (!reduced) {
        rafId = window.requestAnimationFrame(animate);
      }
    };
    animate();

    return () => {
      window.cancelAnimationFrame(rafId);
      dom.removeEventListener('pointerdown', onDown);
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      dom.removeEventListener('wheel', onWheel);
      disposables.forEach((d) => d.dispose && d.dispose());
      grid.geometry.dispose();
      renderer.dispose();
      el.innerHTML = '';
    };
  }, [nodes, edges, reduced, webglFailed, resetTick]);

  if (!nodes.length) {
    return (
      <div className="tl-card-subtle tl-muted" style={{ fontSize: '0.84rem' }}>
        Select or trace a story to explore its 3D Provenance Graph.
      </div>
    );
  }

  return (
    <div className="tl-card-subtle tl-stack" style={{ gap: '0.65rem' }}>
      <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.4rem' }}>
        <div className="tl-row" style={{ gap: '0.4rem' }}>
          <Box size={15} color="#a78bfa" aria-hidden="true" />
          <strong style={{ fontSize: '0.9rem' }}>Interactive 3D Provenance Explorer ({nodes.length} nodes · {edges.length} DB edges)</strong>
        </div>
        <button
          type="button"
          className="tl-btn tl-btn-ghost"
          style={{ minHeight: '28px', fontSize: '0.75rem' }}
          onClick={() => setResetTick((v) => v + 1)}
        >
          <RotateCcw size={12} /> Reset View
        </button>
      </div>

      {/* Legend */}
      <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.4rem', fontSize: '0.72rem' }}>
        {Object.entries(NODE_ROLE_COLORS).map(([role, col]) => (
          <span key={role} className="tl-chip" style={{ borderColor: col, color: col, fontSize: '0.7rem' }}>
            {role.replace(/_/g, ' ')}
          </span>
        ))}
      </div>

      {webglFailed ? (
        <div className="tl-grid-3" role="region" aria-label="2D provenance fallback">
          {nodes.map((n) => (
            <button
              key={n.id}
              type="button"
              className="tl-card-subtle"
              style={{ textAlign: 'left', borderLeft: `3px solid ${n.color}`, cursor: 'pointer' }}
              onClick={() => setSelectedNode(n)}
            >
              <strong style={{ fontSize: '0.84rem' }}>{n.label}</strong>
              <div className="tl-muted" style={{ fontSize: '0.75rem' }}>{n.role.replace(/_/g, ' ')}</div>
            </button>
          ))}
        </div>
      ) : (
        <div
          ref={containerRef}
          aria-label="Interactive 3D Provenance Graph canvas. Drag to orbit, scroll to zoom, click a node to inspect."
          style={{
            width: '100%',
            height: '340px',
            borderRadius: '10px',
            overflow: 'hidden',
            background: 'radial-gradient(circle at center, #0e1a36 0%, #060a14 100%)',
            border: '1px solid var(--border-subtle)',
          }}
        />
      )}

      <div className="tl-muted" style={{ fontSize: '0.76rem' }}>
        Drag to orbit · Scroll to zoom · Click any node to inspect its stored timestamp and provenance role. Edges represent stored database relationships only.
      </div>

      {selectedNode && (
        <div className="tl-card" style={{ padding: '0.75rem', borderColor: selectedNode.color }}>
          <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.4rem' }}>
            <strong>{selectedNode.label}</strong>
            <span className="tl-chip" style={{ borderColor: selectedNode.color, color: selectedNode.color, fontSize: '0.72rem' }}>
              {selectedNode.role.replace(/_/g, ' ')}
            </span>
          </div>
          {selectedNode.title && <div style={{ fontSize: '0.84rem', marginTop: '0.25rem' }}>{selectedNode.title}</div>}
          <div className="tl-mono tl-muted" style={{ fontSize: '0.74rem', marginTop: '0.25rem' }}>
            Language: {selectedNode.language} · Published: {selectedNode.published_at}
          </div>
        </div>
      )}
    </div>
  );
}
