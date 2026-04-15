(function initPricingIntelligenceV1MockData() {
  const DEMO_DATA = {
    meta: {
      generated_at: "2026-04-15T10:30:00Z",
      currency: "UYU",
      item_label: "Monitor multiparamétrico UCI",
      market_proxy_note: "Proxy calculado con fuentes públicas y supuestos de logística; no representa costo real exacto del proveedor.",
    },
    benchmark: {
      historical_winning_min: 182000,
      historical_winning_max: 259000,
      reference_award_price: 231500,
      reference_buyer: "ASSE",
      reference_supplier: "Tecnologia Medica del Sur SAS",
      category: "Equipamiento médico",
      evidence_strength: "fuerte",
    },
    competition: {
      recurring_winner: {
        supplier_name: "Tecnologia Medica del Sur SAS",
        award_frequency_share: 0.43,
      },
      concentration_signal: "media",
      top_competitors: [
        { supplier_name: "Biomedica Oriental SRL", award_count: 8, estimated_share: 0.24 },
        { supplier_name: "Sistemas Hospitalarios del Plata", award_count: 6, estimated_share: 0.18 },
        { supplier_name: "Equipos Clinicos Integrados", award_count: 4, estimated_share: 0.11 },
      ],
    },
    viability: {
      proposed_price: 238000,
      estimated_margin_band_pct: {
        min: 0.06,
        max: 0.14,
      },
      viability_status: "ajustado",
      viability_score: 62,
      rationale: "El precio propuesto cae dentro del rango histórico ganador, pero con presión de competencia y sensibilidad logística.",
    },
    market_reference: {
      estimated_market_price: 244500,
      estimated_import_cost: 197000,
      estimated_taxes_logistics: 28100,
      proxy_quality: "parcial",
      source_notes: [
        "Mercado: listas públicas y cotizaciones de referencia no vinculantes.",
        "Importación: supuestos de flete/seguro con variabilidad por lote y origen.",
      ],
    },
    quality_warnings: [
      "El benchmark histórico cubre 14 adjudicaciones comparables; puede no capturar cambios tecnológicos recientes.",
      "El componente de logística es un proxy y puede variar por ventana de compra.",
    ],
  };

  window.PricingIntelligenceLabV1MockData = {
    getDemoPayload() {
      return structuredClone(DEMO_DATA);
    },
  };
})();
