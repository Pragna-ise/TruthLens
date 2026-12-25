import React from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { Database, FileText, Film, Globe, Image as ImageIcon } from 'lucide-react';

const NODES = [
  { id: 'text', label: 'Text', sub: 'Claims · Entities', icon: FileText, color: '#3b82f6' },
  { id: 'image', label: 'Image', sub: 'OCR · dHash · ELA', icon: ImageIcon, color: '#10b981' },
  { id: 'video', label: 'Video', sub: 'Keyframes · ASR', icon: Film, color: '#8b5cf6' },
  { id: 'url', label: 'URL', sub: 'SSRF · robots.txt', icon: Globe, color: '#f59e0b' },
];

/**
 * Interactive 3D-perspective Multimodal Verification Hub.
 * Strictly driven by the user's selected input tab and REAL processing state
 * (never simulates AI scanning or fabricated percentages).
 */
export default function MultimodalHub3D({ activeTab, onSelectTab, isProcessing = false }) {
  const reduced = useReducedMotion();

  return (
    <div
      className="tl-card-subtle"
      style={{
        perspective: '1000px',
        padding: '0.9rem 1rem',
        background: 'linear-gradient(135deg, rgba(15,23,42,0.9), rgba(10,16,32,0.96))',
      }}
    >
      <div className="tl-row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.75rem', alignItems: 'center' }}>
        {/* 4 Interactive 3D Input Tiles */}
        <div className="tl-grid-4" style={{ flex: '2 1 420px', gap: '0.6rem' }}>
          {NODES.map((node) => {
            const Icon = node.icon;
            const selected = activeTab === node.id;
            return (
              <motion.button
                key={node.id}
                type="button"
                onClick={() => onSelectTab(node.id)}
                whileHover={reduced ? undefined : { y: -3, rotateX: 4, rotateY: -3 }}
                whileTap={reduced ? undefined : { scale: 0.98 }}
                animate={
                  selected && !reduced
                    ? { scale: 1.02, boxShadow: `0 0 18px ${node.color}33` }
                    : { scale: 1, boxShadow: 'none' }
                }
                transition={{ duration: reduced ? 0 : 0.2 }}
                style={{
                  textAlign: 'left',
                  padding: '0.65rem 0.75rem',
                  borderRadius: '10px',
                  background: selected ? 'rgba(17, 29, 54, 0.95)' : 'rgba(9, 14, 28, 0.7)',
                  border: `1.5px solid ${selected ? node.color : 'rgba(148,163,184,0.18)'}`,
                  color: 'inherit',
                  cursor: 'pointer',
                }}
              >
                <div className="tl-row" style={{ gap: '0.4rem', marginBottom: '0.2rem' }}>
                  <Icon size={15} color={node.color} aria-hidden="true" />
                  <strong style={{ fontSize: '0.84rem' }}>{node.label}</strong>
                </div>
                <div className="tl-muted" style={{ fontSize: '0.71rem' }}>{node.sub}</div>
              </motion.button>
            );
          })}
        </div>

        {/* Central Strict DB-Only Engine Core */}
        <motion.div
          animate={
            isProcessing && !reduced
              ? { borderColor: ['#10b981', '#3b82f6', '#10b981'] }
              : { borderColor: 'rgba(16, 185, 129, 0.45)' }
          }
          transition={{ duration: 1.4, repeat: isProcessing ? Infinity : 0 }}
          style={{
            flex: '1 1 210px',
            padding: '0.7rem 0.9rem',
            borderRadius: '12px',
            background: 'rgba(10, 26, 36, 0.85)',
            border: '1.5px solid rgba(16, 185, 129, 0.45)',
          }}
        >
          <div className="tl-row" style={{ gap: '0.45rem' }}>
            <Database size={16} color="#34d399" aria-hidden="true" />
            <strong style={{ fontSize: '0.84rem', color: '#6ee7b7' }}>Central DB-Only Engine</strong>
          </div>
          <div className="tl-muted" style={{ fontSize: '0.73rem', marginTop: '0.2rem' }}>
            {isProcessing
              ? `Active: running ${activeTab.toUpperCase()} pipeline against stored news…`
              : `Ready · Selected input: ${activeTab.toUpperCase()} → Stored Published News`}
          </div>
        </motion.div>
      </div>
    </div>
  );
}
