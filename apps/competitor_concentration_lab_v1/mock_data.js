(function initCompetitorConcentrationLabV1MockData() {
  const DEMO_PAYLOAD = {
    meta: {
      generated_at: "2026-04-18T16:05:00Z",
      tender_id: "arce-current-calls:product-1",
      tender_title: "Compra de insumos medicos",
      organization_scope: "ASSE",
      window_months: 24,
    },
    concentration_summary: {
      level: "high",
      metric_basis: "amount",
      total_awards_considered: 9,
      total_amount_uyu: 860000,
      supplier_count: 3,
      top_1_share: 0.7,
      top_3_share: 1.0,
      top_5_share: 1.0,
    },
    top_suppliers: [
      {
        supplier_view_id: "supplier-view-1",
        entity_id: "entity-1",
        supplier_tax_id: "216684990015",
        supplier_name: "ACME Salud SA",
        awards_count: 6,
        amount_uyu: 600000,
        share_amount_pct: 0.6977,
        share_count_pct: 0.6667,
        latest_award_at: "2026-03-10T00:00:00Z",
        latest_source_url: "https://example.test/demo/1",
      },
      {
        supplier_view_id: "supplier-view-2",
        entity_id: "entity-2",
        supplier_tax_id: "219999990012",
        supplier_name: "Biomedica Oriental SRL",
        awards_count: 2,
        amount_uyu: 180000,
        share_amount_pct: 0.2093,
        share_count_pct: 0.2222,
        latest_award_at: "2026-02-12T00:00:00Z",
        latest_source_url: "https://example.test/demo/2",
      },
      {
        supplier_view_id: "supplier-view-3",
        entity_id: "entity-3",
        supplier_tax_id: "218888880019",
        supplier_name: "Sistemas Hospitalarios del Plata",
        awards_count: 1,
        amount_uyu: 80000,
        share_amount_pct: 0.093,
        share_count_pct: 0.1111,
        latest_award_at: "2025-12-01T00:00:00Z",
        latest_source_url: "https://example.test/demo/3",
      },
    ],
    coverage: {
      status: "sufficient",
      window_months: 24,
      organization_filter_applied: true,
      amount_coverage_ratio: 1.0,
      awards_with_amount: 9,
      awards_without_amount: 0,
    },
    warnings: [],
    disclaimers: [
      "La concentracion observada describe adjudicaciones historicas; no implica colusion ni irregularidad.",
      "Sin filtro de organismo o con muestra chica, la lectura debe tomarse como referencia descriptiva y no concluyente.",
    ],
    actions: {
      product_href: "/product-v2/#/tender/arce-current-calls:product-1",
      graph_href: "/graph-v1/?tender_id=arce-current-calls:product-1",
    },
  };

  window.CompetitorConcentrationLabV1MockData = {
    getDemoPayload() {
      return structuredClone(DEMO_PAYLOAD);
    },
  };
})();
