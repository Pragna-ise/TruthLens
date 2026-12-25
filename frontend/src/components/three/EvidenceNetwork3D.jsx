import React, { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { useReducedMotion } from 'framer-motion';
import { Box, RotateCcw } from 'lucide-react';

/**
 * TruthLens 2.8 Interactive 3D Evidence Network (Evidence Explorer)
 * -----------------------------------------------------------------
 * Visualizes REAL persisted Evidence Explorer records in 3D space using Three.js.
 * Edges are drawn ONLY when two records share an actual stored claim, DNA trace,
 * or parent publisher — NEVER fabricating relationships absent from the database.
 */

const STREAM_OR_CLASS_COLOR = {
  supporting: '#10b981',
  contradicting: '#ef4444',
  mixed: '#f59e0b',
  contextual: '#3b82f6',
  community_leads: '#fbbf24',
  provenance: '#8b5cf6',
};

export default function EvidenceNetwork3D({ items = [], onSelectEvidence }) {
  const containerRef = useRef(null);
  const reduced = useReducedMotion();
  const [webglFailed, setWebglFailed] = useState(false);
  const [selected, setSelected] = useState(null);
  const [resetTick, setResetTick] = useState(0);

  const { nodes, edges } = useMemo(() => {
    const slice = (items || []).slice(0, 28);
    const mapped = slice.map((it, idx) => {
      const key =
        it.stream === 'community_leads'
          ? 'community_leads'
          : it.stream === 'provenance'
          ? 'provenance'
          : it.classification || 'contextual';
      return {
        id: it.evidence_id || `ev-${idx}`,
        publisher: it.publisher || 'Stored Source',
        claim: (it.associated_claim || it.original_article_title || '').slice(0, 120),
        classification: it.classification || it.stream_label,
        stream: it.stream,
        color: STREAM_OR_CLASS_COLOR[key] || '#3b82f6',
        raw: it,
      };
    });

    // Build ONLY real DB-backed edges (shared associated_claim or shared DNA trace ID)
    const realEdges = [];
    for (let i = 0; i < mapped.length; i += 1) {
      for (let j = i + 1; j < mapped.length; j += 1) {
        const a = mapped[i].raw;
        const b = mapped[j].raw;
        const sameClaim = a.associated_claim && b.associated_claim && a.associated_claim === b.associated_claim;
        const sharedDna = (a.related_dna_traces || []).some((d) => (b.related_dna_traces || []).includes(d));
        if (sameClaim || sharedDna) {
          realEdges.push({ from: i, to: j, color: sharedDna ? '#8b5cf6' : '#38bdf8' });
        }
      }
    }
    return { nodes: mapped, edges: realEdges.slice(0, 48) };
  }, [items]);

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
    const height = 300;
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    el.innerHTML = '';
    el.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 100);
    let theta = 0.4;
    let phi = 1.25;
    let radius = 14;
    const updateCamera = () => {
      camera.position.set(
        radius * Math.sin(phi) * Math.sin(theta),
        radius * Math.cos(phi),
        radius * Math.sin(phi) * Math.cos(theta)
      );
      camera.lookAt(0, 0, 0);
    };
    updateCamera();

    scene.add(new THREE.AmbientLight(0xdbeafe, 0.85));
    const dl = new THREE.DirectionalLight(0xffffff, 0.85);
    dl.position.set(6, 10, 8);
    scene.add(dl);

    const disposables = [];
    const meshes = [];
    const positions = [];

    nodes.forEach((n, idx) => {
      const angle = (idx / Math.max(nodes.length, 1)) * Math.PI * 2;
      const ring = n.stream === 'published_news' ? 4.2 : (n.stream === 'provenance' ? 2.4 : 6.0);
      const x = Math.cos(angle) * ring;
      const z = Math.sin(angle) * ring;
      const y = ((idx % 5) - 2) * 0.7;
      const pos = new THREE.Vector3(x, y, z);
      positions.push(pos);

      const geom = n.stream === 'community_leads'
        ? new THREE.OctahedronGeometry(0.36, 0)
        : new THREE.SphereGeometry(0.35, 20, 20);
      const mat = new THREE.MeshStandardMaterial({
        color: new THREE.Color(n.color),
        emissive: new THREE.Color(n.color),
        emissiveIntensity: 0.25,
        roughness: 0.35,
      });
      const mesh = new THREE.Mesh(geom, mat);
      mesh.position.copy(pos);
      mesh.userData = { node: n };
      scene.add(mesh);
      meshes.push(mesh);
      disposables.push(geom, mat);
    });

    edges.forEach((e) => {
      const g = new THREE.BufferGeometry().setFromPoints([positions[e.from], positions[e.to]]);
      const m = new THREE.LineBasicMaterial({ color: new THREE.Color(e.color), transparent: true, opacity: 0.55 });
      scene.add(new THREE.Line(g, m));
      disposables.push(g, m);
    });

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    let dragging = false;
    let moved = false;
    let lx = 0;
    let ly = 0;

    const onDown = (e) => { dragging = true; moved = false; lx = e.clientX; ly = e.clientY; };
    const onMove = (e) => {
      if (!dragging) return;
      const dx = e.clientX - lx;
      const dy = e.clientY - ly;
      if (Math.abs(dx) > 2 || Math.abs(dy) > 2) moved = true;
      theta -= dx * 0.008;
      phi = Math.max(0.35, Math.min(2.6, phi - dy * 0.008));
      lx = e.clientX;
      ly = e.clientY;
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
          setSelected(picked);
          if (onSelectEvidence) onSelectEvidence(picked.raw);
        }
      }
      dragging = false;
    };

    const dom = renderer.domElement;
    dom.style.cursor = 'grab';
    dom.addEventListener('pointerdown', onDown);
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);

    let rafId = 0;
    const animate = () => {
      if (!reduced && !dragging) {
        theta += 0.0015;
        updateCamera();
      }
      renderer.render(scene, camera);
      if (!reduced) rafId = window.requestAnimationFrame(animate);
    };
    animate();

    return () => {
      window.cancelAnimationFrame(rafId);
      dom.removeEventListener('pointerdown', onDown);
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      disposables.forEach((d) => d.dispose && d.dispose());
      renderer.dispose();
      el.innerHTML = '';
    };
  }, [nodes, edges, reduced, webglFailed, resetTick]);

  if (!nodes.length) return null;

  return (
    <div className="tl-card-subtle tl-stack" style={{ gap: '0.6rem' }}>
      <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.4rem' }}>
        <div className="tl-row" style={{ gap: '0.4rem' }}>
          <Box size={15} color="#10b981" aria-hidden="true" />
          <strong style={{ fontSize: '0.88rem' }}>3D Evidence Relationship Network ({nodes.length} records · {edges.length} verified DB links)</strong>
        </div>
        <button type="button" className="tl-btn tl-btn-ghost" style={{ minHeight: '28px', fontSize: '0.75rem' }} onClick={() => setResetTick((v) => v + 1)}>
          <RotateCcw size={12} /> Reset View
        </button>
      </div>

      <div className="tl-row" style={{ flexWrap: 'wrap', gap: '0.35rem', fontSize: '0.7rem' }}>
        <span className="tl-chip" style={{ borderColor: '#10b981', color: '#34d399' }}>Supporting</span>
        <span className="tl-chip" style={{ borderColor: '#ef4444', color: '#f87171' }}>Contradicting</span>
        <span className="tl-chip" style={{ borderColor: '#3b82f6', color: '#93c5fd' }}>Contextual</span>
        <span className="tl-chip" style={{ borderColor: '#fbbf24', color: '#fcd34d' }}>Community Lead (Unverified)</span>
        <span className="tl-chip" style={{ borderColor: '#8b5cf6', color: '#c4b5fd' }}>Information DNA</span>
      </div>

      {webglFailed ? (
        <div className="tl-muted" style={{ fontSize: '0.8rem' }}>WebGL unavailable on this device; use the structured Evidence Inspector table below.</div>
      ) : (
        <div
          ref={containerRef}
          aria-label="Interactive 3D Evidence Relationship Network. Click any node to inspect the stored evidence record."
          style={{
            width: '100%',
            height: '300px',
            borderRadius: '10px',
            overflow: 'hidden',
            background: 'radial-gradient(circle at center, #0c1f2e 0%, #060a14 100%)',
            border: '1px solid var(--border-subtle)',
          }}
        />
      )}

      {selected && (
        <div className="tl-card" style={{ padding: '0.7rem', borderColor: selected.color }}>
          <div className="tl-row" style={{ justifyContent: 'space-between', gap: '0.4rem' }}>
            <strong>{selected.publisher} ({selected.id})</strong>
            <span className="tl-chip" style={{ borderColor: selected.color, color: selected.color, fontSize: '0.7rem' }}>
              {selected.classification}
            </span>
          </div>
          <div className="tl-muted" style={{ fontSize: '0.82rem', marginTop: '0.25rem' }}>{selected.claim}</div>
        </div>
      )}
    </div>
  );
}
