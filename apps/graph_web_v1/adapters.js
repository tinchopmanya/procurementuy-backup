(function () {
  const NODE_FALLBACK_TYPE = "Evidence";
  const EDGE_FALLBACK_TYPE = "RELATED";

  function normalizeNode(raw = {}) {
    const id = String(raw.id ?? raw.node_id ?? raw.key ?? `node-${Math.random().toString(36).slice(2, 10)}`);
    const type = String(raw.type ?? raw.kind ?? NODE_FALLBACK_TYPE);
    return {
      id,
      type,
      label: String(raw.label ?? raw.name ?? id),
      status: String(raw.status ?? "unknown"),
      score: Number.isFinite(Number(raw.score)) ? Number(raw.score) : null,
      source_ref: raw.source_ref ?? raw.sourceRef ?? "",
      meta: raw.meta && typeof raw.meta === "object" ? raw.meta : {},
    };
  }

  function normalizeEdge(raw = {}, index = 0) {
    const source = String(raw.source ?? raw.from ?? raw.origin ?? "");
    const target = String(raw.target ?? raw.to ?? raw.destination ?? "");
    return {
      id: String(raw.id ?? `${source}-${target}-${index}`),
      source,
      target,
      type: String(raw.type ?? raw.kind ?? EDGE_FALLBACK_TYPE),
      label: String(raw.label ?? raw.type ?? EDGE_FALLBACK_TYPE),
      weight: Number.isFinite(Number(raw.weight)) ? Number(raw.weight) : 1,
    };
  }

  function adaptGraphPayload(payload = {}) {
    const rawNodes = Array.isArray(payload.nodes) ? payload.nodes : [];
    const rawEdges = Array.isArray(payload.edges) ? payload.edges : [];
    const nodes = rawNodes.map(normalizeNode);
    const nodeSet = new Set(nodes.map((node) => node.id));
    const edges = rawEdges
      .map((edge, index) => normalizeEdge(edge, index))
      .filter((edge) => edge.source && edge.target && nodeSet.has(edge.source) && nodeSet.has(edge.target));
    return { nodes, edges };
  }

  window.GraphV1Adapters = {
    adaptGraphPayload,
    normalizeNode,
    normalizeEdge,
  };
})();
