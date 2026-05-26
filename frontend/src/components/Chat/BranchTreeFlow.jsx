import { useCallback, useEffect, useMemo, useRef } from "react";
import {
  Background,
  Controls,
  Handle,
  Position,
  ReactFlow,
  useEdgesState,
  useNodesState,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { branchTreeToFlow } from "../../utils/branchGraphToFlow";
import { buildBranchTree } from "../../utils/buildBranchGraph";
import BranchTabMenu from "./BranchTabMenu";

const POSITION_MAP = {
  top: Position.Top,
  bottom: Position.Bottom,
  left: Position.Left,
  right: Position.Right,
};

function BranchFlowNode({ data }) {
  const isMindmap = data.layout === "mindmap";
  const targetPos = data.targetPosition
    ? POSITION_MAP[data.targetPosition]
    : null;
  const sourcePos = data.sourcePosition
    ? POSITION_MAP[data.sourcePosition]
    : null;

  const borderColor =
    data.sectorColor && !data.isActive ? data.sectorColor : undefined;

  const menu = data.canManage && (
    <div className="nodrag nopan absolute -right-1 -top-1 z-10">
      <BranchTabMenu
        variant="graph"
        isMain={false}
        onRename={data.onRename}
        onDelete={data.onDelete}
      />
    </div>
  );

  if (isMindmap) {
    return (
      <div className="group/node relative">
        {menu}
        {targetPos && (
          <Handle
            type="target"
            position={targetPos}
            className="!h-2 !w-2 !border-2 !bg-[var(--color-surface)]"
            style={{ borderColor: borderColor || "#8b8b9a" }}
          />
        )}
        <div
          className={`flex cursor-grab flex-col items-center justify-center text-center shadow-md active:cursor-grabbing ${
            data.isRoot
              ? "h-[100px] w-[100px] rounded-full border-[3px] text-[11px] font-semibold"
              : "min-h-[52px] min-w-[100px] max-w-[160px] rounded-full border-2 px-3 py-2 text-[11px] font-medium"
          } ${
            data.isActive
              ? "border-[var(--color-accent)] bg-[var(--color-accent)] text-white"
              : "border-[var(--color-border)] bg-[var(--color-surface-overlay)] text-[var(--color-text)]"
          }`}
          style={
            !data.isActive && borderColor
              ? { borderColor, boxShadow: `0 0 12px ${borderColor}33` }
              : undefined
          }
        >
          <span className="mb-0.5 text-base opacity-90" aria-hidden>
            🌿
          </span>
          <span className="line-clamp-3 leading-tight">{data.label}</span>
        </div>
        {sourcePos && (
          <Handle
            type="source"
            position={sourcePos}
            className="!h-2 !w-2 !border-2 !bg-[var(--color-surface)]"
            style={{ borderColor: borderColor || "#8b8b9a" }}
          />
        )}
      </div>
    );
  }

  const hTarget = targetPos ?? Position.Left;
  const hSource = sourcePos ?? Position.Right;

  return (
    <div className="group/node relative">
      {menu}
      <Handle
        type="target"
        position={hTarget}
        className="!h-2 !w-2 !border-2 !border-[#8b8b9a] !bg-[var(--color-surface)]"
      />
      <div
        className={`min-w-[120px] max-w-[200px] rounded-lg border px-3 py-2 text-center text-xs font-medium shadow-md ${
          data.isActive
            ? "border-[var(--color-accent)] bg-[var(--color-accent)] text-white"
            : "border-[var(--color-border)] bg-[var(--color-surface-overlay)] text-[var(--color-text)]"
        }`}
      >
        <span className="mr-1 opacity-80">🌿</span>
        <span className="break-words">{data.label}</span>
      </div>
      <Handle
        type="source"
        position={hSource}
        className="!h-2 !w-2 !border-2 !border-[#8b8b9a] !bg-[var(--color-surface)]"
      />
    </div>
  );
}

const nodeTypes = { branchNode: BranchFlowNode };

function enrichNodes(flowNodes, tree, layout, onRename, onDelete) {
  const branchesById = new Map(tree.branches.map((b) => [b.id, b]));

  return flowNodes.map((n) => ({
    ...n,
    draggable: layout === "mindmap",
    data: {
      ...n.data,
      canManage: !n.data.isMain,
      onRename: () => {
        const b = branchesById.get(n.id);
        if (b) onRename?.(b);
      },
      onDelete: () => {
        const b = branchesById.get(n.id);
        if (b) onDelete?.(b);
      },
    },
  }));
}

export default function BranchTreeFlow({
  tree,
  layout = "decision",
  activeBranchId,
  onSelectBranch,
  onRename,
  onDelete,
}) {
  const mainBranchId = tree?.main_branch_id;
  const root = useMemo(() => buildBranchTree(tree), [tree]);
  const layoutKey = useRef("");
  const onRenameRef = useRef(onRename);
  const onDeleteRef = useRef(onDelete);
  onRenameRef.current = onRename;
  onDeleteRef.current = onDelete;

  const flow = useMemo(
    () =>
      branchTreeToFlow(root, mainBranchId, activeBranchId, layout),
    [root, mainBranchId, activeBranchId, layout]
  );

  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);

  useEffect(() => {
    const structureKey = `${layout}-${tree?.branches?.map((b) => b.id).join(",")}-${activeBranchId}`;
    const layoutChanged = layoutKey.current !== structureKey;
    layoutKey.current = structureKey;

    setNodes((prev) => {
      const posById = new Map(prev.map((n) => [n.id, n.position]));
      const enriched = enrichNodes(
        flow.nodes,
        tree,
        layout,
        (b) => onRenameRef.current?.(b),
        (b) => onDeleteRef.current?.(b)
      );
      return enriched.map((n) => ({
        ...n,
        position: layoutChanged ? n.position : (posById.get(n.id) ?? n.position),
      }));
    });
    setEdges(flow.edges);
  }, [flow, tree, layout, activeBranchId, setNodes, setEdges]);

  const onNodeClick = useCallback(
    (_, node) => {
      onSelectBranch?.(node.id);
    },
    [onSelectBranch]
  );

  if (!root) {
    return (
      <p className="py-8 text-center text-sm text-[var(--color-text-muted)]">
        Aucune branche à afficher
      </p>
    );
  }

  const defaultEdgeOptions = useMemo(
    () => ({
      type: layout === "mindmap" ? "default" : "smoothstep",
      style: { stroke: "#8b8b9a", strokeWidth: 2 },
    }),
    [layout]
  );

  const isMindmap = layout === "mindmap";

  return (
    <div className="branch-tree-flow h-[min(65vh,480px)] w-full rounded-xl border border-[var(--color-border-subtle)] bg-[var(--color-surface)]">
      {isMindmap && (
        <p className="border-b border-[var(--color-border-subtle)] px-3 py-1.5 text-[10px] text-[var(--color-text-muted)]">
          Glissez les nœuds pour réorganiser · Clic pour ouvrir · ⋮ pour renommer
          ou supprimer
        </p>
      )}
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onNodeClick={onNodeClick}
        nodeTypes={nodeTypes}
        defaultEdgeOptions={defaultEdgeOptions}
        nodesDraggable={isMindmap}
        nodesConnectable={false}
        elementsSelectable
        panOnDrag={[1, 2]}
        selectionOnDrag={false}
        fitView
        fitViewOptions={{ padding: 0.4, maxZoom: 1.1 }}
        minZoom={0.1}
        maxZoom={1.5}
        proOptions={{ hideAttribution: true }}
      >
        <Background gap={20} color="#2e2e38" />
        <Controls showInteractive={false} />
      </ReactFlow>
    </div>
  );
}
