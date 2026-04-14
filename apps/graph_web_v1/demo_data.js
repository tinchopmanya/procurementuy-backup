(function () {
  const PROCUREMENT_GRAPH_DEMO = {
    nodes: [
      { id: "org-imm", type: "Org", label: "Intendencia de Montevideo", status: "active", score: 92, source_ref: "arce:org:imm", meta: { area: "Compras" } },
      { id: "tender-2026-31", type: "Tender", label: "Licitación 31/2026 · Mantenimiento vial", status: "published", score: 84, source_ref: "arce:tender:31-2026", meta: { closing_date: "2026-05-02" } },
      { id: "doc-pliego", type: "Document", label: "Pliego General", status: "parsed", score: 79, source_ref: "doc:pliego-general.pdf", meta: { pages: 52 } },
      { id: "doc-anexo", type: "Document", label: "Anexo Técnico", status: "parsed", score: 71, source_ref: "doc:anexo-tecnico.pdf", meta: { pages: 22 } },
      { id: "rule-garantia", type: "Rule", label: "Garantía de mantenimiento de oferta", status: "extracted", score: 88, source_ref: "fact:rule:garantia", meta: { amount: "2%" } },
      { id: "item-asfalto", type: "Item", label: "Rubro · Mezcla asfáltica", status: "classified", score: 76, source_ref: "item:asfalto", meta: { family: "Obra vial" } },
      { id: "supplier-rut1", type: "Supplier", label: "Infra Sur S.A.", status: "bidder", score: 73, source_ref: "supplier:217001230019", meta: { rut: "217001230019" } },
      { id: "supplier-rut2", type: "Supplier", label: "Vías del Plata SRL", status: "bidder", score: 69, source_ref: "supplier:216889990017", meta: { rut: "216889990017" } },
      { id: "award-1", type: "Award", label: "Adjudicación parcial", status: "awarded", score: 81, source_ref: "award:res-183-2026", meta: { amount: "UYU 31.2M" } },
      { id: "evidence-1", type: "Evidence", label: "Resolución de adjudicación", status: "verified", score: 91, source_ref: "evidence:page:14", meta: { page: 14 } },
      { id: "evidence-2", type: "Evidence", label: "Tabla comparativa de ofertas", status: "verified", score: 82, source_ref: "evidence:page:18", meta: { page: 18 } }
    ],
    edges: [
      { id: "e1", source: "org-imm", target: "tender-2026-31", type: "PUBLISHED", label: "Publica", weight: 2 },
      { id: "e2", source: "tender-2026-31", target: "doc-pliego", type: "HAS_DOCUMENT", label: "Incluye", weight: 2 },
      { id: "e3", source: "tender-2026-31", target: "doc-anexo", type: "HAS_DOCUMENT", label: "Incluye", weight: 2 },
      { id: "e4", source: "doc-pliego", target: "rule-garantia", type: "YIELDS_RULE", label: "Deriva regla", weight: 1 },
      { id: "e5", source: "tender-2026-31", target: "item-asfalto", type: "HAS_ITEM", label: "Contiene rubro", weight: 1 },
      { id: "e6", source: "tender-2026-31", target: "supplier-rut1", type: "BID_BY", label: "Recibe oferta", weight: 1 },
      { id: "e7", source: "tender-2026-31", target: "supplier-rut2", type: "BID_BY", label: "Recibe oferta", weight: 1 },
      { id: "e8", source: "award-1", target: "supplier-rut1", type: "AWARDED_TO", label: "Adjudica a", weight: 2 },
      { id: "e9", source: "award-1", target: "evidence-1", type: "EVIDENCE_FROM", label: "Sustentado por", weight: 1 },
      { id: "e10", source: "supplier-rut1", target: "supplier-rut2", type: "SIMILAR_TO", label: "Compiten en rubro", weight: 1 },
      { id: "e11", source: "doc-anexo", target: "evidence-2", type: "EVIDENCE_FROM", label: "Expone ofertas", weight: 1 },
      { id: "e12", source: "tender-2026-31", target: "award-1", type: "YIELDS_RULE", label: "Resuelve", weight: 1 }
    ]
  };

  window.GraphV1DemoData = {
    procurementScenario: PROCUREMENT_GRAPH_DEMO,
  };
})();
