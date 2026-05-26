/**
 * Convertit l’arbre de branches (`buildBranchTree`) en nœuds/arêtes React Flow.
 *
 * Entrée : `BranchTreeNode` (branches + enfants), pas le graphe messages.
 * Sortie : `{ nodes, edges }` pour @xyflow/react, type de nœud `branchNode`.
 *
 * Modes (`BranchLayoutMode`) :
 * - `decision` : arbre horizontal gauche→droite (profondeur = colonne, feuilles empilées).
 * - `mindmap` : hub central, anneaux radiaux, secteurs colorés par branche de 1er niveau.
 */

/** @typedef {'mindmap' | 'decision'} BranchLayoutMode */

/** Espace horizontal entre niveaux de profondeur (layout decision). */
const COL_GAP = 260;
/** Espace vertical entre feuilles sœurs (layout decision). */
const ROW_GAP = 76;
const NODE_W = 150;
const NODE_H = 44;

/** Couleurs par secteur (1re couronne du mindmap). */
const SECTOR_COLORS = [
  "#ef4444",
  "#f97316",
  "#eab308",
  "#84cc16",
  "#22c55e",
  "#14b8a6",
  "#3b82f6",
  "#6366f1",
  "#a855f7",
  "#ec4899",
];

/** Distance entre anneaux concentriques (mindmap). */
const RING_GAP = 200;
const MINDMAP_CENTER_X = 520;
const MINDMAP_CENTER_Y = 340;

/**
 * Choix des handles React Flow selon la direction du rayon (0 = droite, sens trigonométrique).
 *
 * @param {number} angle - radians, 0 = droite
 * @returns {'top'|'bottom'|'left'|'right'}
 */
function angleToPosition(angle) {
  const a = ((angle % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
  if (a < Math.PI / 4 || a >= (7 * Math.PI) / 4) return "right";
  if (a < (3 * Math.PI) / 4) return "bottom";
  if (a < (5 * Math.PI) / 4) return "left";
  return "top";
}

/**
 * @param {import('./buildBranchGraph').BranchTreeNode|null} root
 * @param {string} mainBranchId
 * @param {string|null} activeBranchId
 * @param {BranchLayoutMode} layout
 * @returns {{ nodes: object[], edges: object[] }}
 */
export function branchTreeToFlow(
  root,
  mainBranchId,
  activeBranchId,
  layout = "decision"
) {
  if (!root) return { nodes: [], edges: [] };

  const nodes = [];
  const edges = [];
  /** Compteur de feuilles visitées — fixe la coordonnée Y des terminaux (layout decision). */
  let leafIndex = 0;

  function label(branch) {
    return branch.title || (branch.id === mainBranchId ? "Principal" : "Branche");
  }

  function pushEdge(parentId, childId, edgeType = "smoothstep") {
    edges.push({
      id: `e-${parentId}-${childId}`,
      source: parentId,
      target: childId,
      type: edgeType,
      style: { stroke: "#8b8b9a", strokeWidth: 2 },
    });
  }

  function pushNode(branch, x, y, data) {
    nodes.push({
      id: branch.id,
      type: "branchNode",
      position: { x, y },
      data: {
        label: label(branch),
        isActive: branch.id === activeBranchId,
        isMain: branch.id === mainBranchId,
        layout,
        ...data,
      },
    });
  }

  /**
   * Layout « arbre de décision » : post-order sur les enfants pour centrer le parent
   * verticalement entre le premier et le dernier descendant.
   *
   * @returns {{ top: number, bottom: number }} borne Y du sous-arbre
   */
  function layoutHorizontal(node, depth) {
    const { branch, children } = node;

    if (!children.length) {
      const y = leafIndex * ROW_GAP;
      leafIndex += 1;
      pushNode(branch, depth * COL_GAP, y, {
        targetPosition: "left",
        sourcePosition: "right",
      });
      return { top: y, bottom: y };
    }

    const bounds = children.map((c) => layoutHorizontal(c, depth + 1));
    const top = bounds[0].top;
    const bottom = bounds[bounds.length - 1].bottom;
    const y = (top + bottom) / 2;

    pushNode(branch, depth * COL_GAP, y, {
      targetPosition: depth > 0 ? "left" : undefined,
      sourcePosition: "right",
    });
    for (const child of children) {
      pushEdge(branch.id, child.branch.id);
    }

    return { top, bottom };
  }

  /**
   * Mindmap radiale : partage l’arc [angleStart, angleEnd] entre enfants
   * proportionnellement au nombre de feuilles sous chacun (évite les chevauchements).
   */
  function layoutRadial(node, depth, angleStart, angleEnd, sectorColor) {
    const { branch, children } = node;
    const rawAngle = (angleStart + angleEnd) / 2;
    // 0 rad = droite en math ; on décale de -π/2 pour que le hub « Principal » soit en haut.
    const angle = rawAngle - Math.PI / 2;
    const radius = depth * RING_GAP;
    const cx = MINDMAP_CENTER_X;
    const cy = MINDMAP_CENTER_Y;

    const x = cx + radius * Math.cos(angle) - NODE_W / 2;
    const y = cy + radius * Math.sin(angle) - NODE_H / 2;

    const isRoot = depth === 0;
    const outward = angleToPosition(angle);
    const inward = angleToPosition(angle + Math.PI);

    pushNode(branch, x, y, {
      isRoot,
      depth,
      sectorColor,
      targetPosition: isRoot ? undefined : inward,
      sourcePosition: children.length ? outward : undefined,
    });

    if (!children.length) return;

    const leafCounts = children.map(countLeaves);
    const total = leafCounts.reduce((a, b) => a + b, 0);
    let cursor = angleStart;

    children.forEach((child, i) => {
      const span = ((angleEnd - angleStart) * leafCounts[i]) / total;
      const childColor =
        depth === 0 ? SECTOR_COLORS[i % SECTOR_COLORS.length] : sectorColor;
      pushEdge(branch.id, child.branch.id, "default");
      layoutRadial(child, depth + 1, cursor, cursor + span, childColor);
      cursor += span;
    });
  }

  if (layout === "decision") {
    layoutHorizontal(root, 0);
  } else {
    layoutRadial(root, 0, 0, 2 * Math.PI, null);
  }

  return { nodes, edges };
}

/** Nombre de feuilles sous un nœud (pour répartir les angles en mindmap). */
function countLeaves(node) {
  if (!node.children.length) return 1;
  return node.children.reduce((s, c) => s + countLeaves(c), 0);
}
