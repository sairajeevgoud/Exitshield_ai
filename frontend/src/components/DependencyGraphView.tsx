import { useMemo, useState } from 'react';
import {
  Background,
  Controls,
  MarkerType,
  Position,
  ReactFlow,
  type Edge,
  type Node,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { Info } from 'lucide-react';
import type { DependencyGraphResponse, GraphNodeData } from '../types/offboarding';

function nodePalette(node: GraphNodeData): {
  border: string;
  background: string;
  badge: string;
  badgeText: string;
} {
  if (node.node_type === 'memory_precedent') {
    return {
      border: '#2dd4bf',
      background: '#0d2936',
      badge: 'HINDSIGHT PRECEDENT',
      badgeText: '#5eead4',
    };
  }
  if (node.node_type === 'employee') {
    return {
      border: '#38bdf8',
      background: '#0d203f',
      badge: 'DEPARTING EMPLOYEE',
      badgeText: '#7dd3fc',
    };
  }
  if (node.node_type === 'impact') {
    return {
      border: node.risk_level === 'CRITICAL' ? '#fb7185' : '#fbbf24',
      background: '#241a14',
      badge: `DOWNSTREAM • ${node.risk_level}`,
      badgeText: '#fcd34d',
    };
  }
  if (node.risk_level === 'CRITICAL') {
    return {
      border: '#fb7185',
      background: '#2a1221',
      badge: 'APPLICATION • CRITICAL',
      badgeText: '#fda4af',
    };
  }
  if (node.risk_level === 'HIGH') {
    return {
      border: '#fbbf24',
      background: '#261e12',
      badge: 'APPLICATION • NON-SSO',
      badgeText: '#fcd34d',
    };
  }
  return {
    border: '#334155',
    background: '#111c34',
    badge: `APPLICATION • ${node.risk_level}`,
    badgeText: '#94a3b8',
  };
}

export function DependencyGraphView({ graph }: { graph: DependencyGraphResponse }) {
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(
    graph.nodes[0]?.id ?? null,
  );

  const selectedNode = useMemo(
    () => graph.nodes.find((n) => n.id === selectedNodeId) ?? graph.nodes[0] ?? null,
    [graph.nodes, selectedNodeId],
  );

  const connectedEdges = useMemo(() => {
    if (!selectedNode) return [];
    return graph.edges.filter(
      (e) => e.source === selectedNode.id || e.target === selectedNode.id,
    );
  }, [graph.edges, selectedNode]);

  const flowNodes: Node[] = useMemo(
    () =>
      graph.nodes.map((node) => {
        const colors = nodePalette(node);
        const isSelected = selectedNode?.id === node.id;
        return {
          id: node.id,
          position: node.position,
          sourcePosition: Position.Right,
          targetPosition: Position.Left,
          data: {
            label: (
              <div className="text-left space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span
                    className="text-[10px] font-mono uppercase tracking-wider font-semibold"
                    style={{ color: colors.badgeText }}
                  >
                    {colors.badge}
                  </span>
                </div>
                <div className="text-xs font-semibold text-white leading-snug">
                  {node.label}
                </div>
                {node.subtitle && (
                  <div className="text-[10px] text-slate-300 leading-tight line-clamp-2">
                    {node.subtitle}
                  </div>
                )}
              </div>
            ),
          },
          style: {
            width: 248,
            borderRadius: '10px',
            border: `${isSelected ? '2.5px' : '1.5px'} solid ${
              isSelected ? '#ffffff' : colors.border
            }`,
            background: colors.background,
            color: '#f1f5f9',
            padding: '10px 12px',
            boxShadow: isSelected
              ? '0 0 0 2px rgba(45,212,191,0.45), 0 8px 24px rgba(0,0,0,0.45)'
              : '0 6px 20px rgba(0,0,0,0.35)',
            cursor: 'pointer',
          },
        };
      }),
    [graph.nodes, selectedNode?.id],
  );

  const flowEdges: Edge[] = useMemo(
    () =>
      graph.edges.map((edge) => {
        const stroke =
          edge.edge_type === 'memory_precedent'
            ? '#2dd4bf'
            : edge.edge_type === 'continuity_dependency'
              ? '#fbbf24'
              : '#64748b';

        return {
          id: edge.id,
          source: edge.source,
          target: edge.target,
          label: edge.label,
          animated: edge.animated,
          markerEnd: { type: MarkerType.ArrowClosed, color: stroke },
          style: { stroke, strokeWidth: 1.75 },
          labelStyle: { fill: '#cbd5e1', fontSize: 10, fontFamily: 'monospace' },
          labelBgStyle: { fill: '#091122', fillOpacity: 0.9 },
        };
      }),
    [graph.edges],
  );

  return (
    <div className="space-y-3">
      {/* Legend & Quick Node Selector */}
      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] bg-navy-950/70 border border-slate-800 rounded-lg px-3 py-2">
        <div className="flex flex-wrap items-center gap-3">
          <span className="inline-flex items-center gap-1.5 text-sky-300">
            <span className="h-2.5 w-2.5 rounded-sm bg-sky-400" /> Employee
          </span>
          <span className="inline-flex items-center gap-1.5 text-rose-300">
            <span className="h-2.5 w-2.5 rounded-sm bg-rose-400" /> Critical / Non-SSO
          </span>
          <span className="inline-flex items-center gap-1.5 text-amber-300">
            <span className="h-2.5 w-2.5 rounded-sm bg-amber-400" /> Continuity Dependency
          </span>
          <span className="inline-flex items-center gap-1.5 text-teal-300">
            <span className="h-2.5 w-2.5 rounded-sm bg-teal-400" /> Hindsight Precedent
          </span>
        </div>
        <span className="text-slate-400 font-mono">Click any node to inspect details</span>
      </div>

      {/* Interactive React Flow Canvas */}
      <div
        className="h-[420px] w-full rounded-xl border border-slate-800 bg-navy-950 overflow-hidden"
        aria-label="Employee access and dependency graph"
      >
        <ReactFlow
          nodes={flowNodes}
          edges={flowEdges}
          onNodeClick={(_evt, node) => setSelectedNodeId(node.id)}
          fitView
          fitViewOptions={{ padding: 0.2 }}
          proOptions={{ hideAttribution: true }}
        >
          <Background color="#1e293b" gap={20} />
          <Controls className="!bg-navy-900 !border-slate-700 !text-slate-200" />
        </ReactFlow>
      </div>

      {/* Keyboard-Accessible Node Quick Buttons + Supporting Inspector Card */}
      <div className="rounded-xl border border-slate-800 bg-navy-950/85 p-4 space-y-3 text-xs">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="text-slate-400 mr-1 inline-flex items-center gap-1">
            <Info className="h-3.5 w-3.5 text-teal-300" aria-hidden="true" />
            Inspect Node:
          </span>
          {graph.nodes.map((node) => (
            <button
              key={node.id}
              type="button"
              onClick={() => setSelectedNodeId(node.id)}
              className={`rounded px-2 py-1 text-[11px] font-mono border transition-colors cursor-pointer ${
                selectedNode?.id === node.id
                  ? 'border-teal-400/60 bg-teal-500/20 text-teal-200'
                  : 'border-slate-800 bg-navy-900 text-slate-300 hover:border-slate-700'
              }`}
            >
              {node.label}
            </button>
          ))}
        </div>

        {selectedNode && (
          <div className="rounded-lg border border-slate-800 bg-navy-900/90 p-3.5 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="font-semibold text-white text-sm">{selectedNode.label}</div>
              <span className="font-mono text-[10px] px-2 py-0.5 rounded bg-navy-950 border border-slate-700 text-teal-300 uppercase">
                {selectedNode.node_type.replace('_', ' ')} • {selectedNode.risk_level}
              </span>
            </div>
            {selectedNode.subtitle && (
              <p className="text-slate-300">{selectedNode.subtitle}</p>
            )}
            {Object.keys(selectedNode.metadata).length > 0 && (
              <dl className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 gap-y-1 pt-2 border-t border-slate-800/80">
                {Object.entries(selectedNode.metadata).map(([k, v]) => {
                  if (v === null || v === undefined || v === '') return null;
                  return (
                    <div key={k} className="flex items-start justify-between gap-2">
                      <dt className="text-slate-400 font-mono text-[11px]">{k}:</dt>
                      <dd className="text-slate-200 font-mono text-[11px] text-right break-words">
                        {typeof v === 'boolean' ? (v ? 'Yes' : 'No') : String(v)}
                      </dd>
                    </div>
                  );
                })}
              </dl>
            )}
            {connectedEdges.length > 0 && (
              <div className="pt-2 border-t border-slate-800/80 text-[11px] text-slate-400">
                Relationships:{' '}
                {connectedEdges.map((e) => e.label).join(' • ')}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
