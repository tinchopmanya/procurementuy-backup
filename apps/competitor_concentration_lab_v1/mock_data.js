(function initCompetitorConcentrationLabV1MockData() {
  const DEMO_PAYLOAD = {
    meta: {
      generated_at: "2026-04-15T15:20:00Z",
      analysis_period: "2024-01 a 2026-03",
      category: "Equipamiento médico crítico",
      organization_scope: "ASSE + MSP",
    },
    concentration_summary: {
      concentration_level: "alta",
      recurring_winner: "Tecnologia Medica del Sur SAS",
      recurring_winner_share: 0.46,
      recurring_winner_wins: 23,
      total_awards_analyzed: 50,
      data_strength: "fuerte",
    },
    competitor_ranking: [
      {
        supplier_name: "Tecnologia Medica del Sur SAS",
        wins: 23,
        share: 0.46,
        last_award_at: "2026-03-10T10:00:00Z",
        dominance_signal: "alta",
      },
      {
        supplier_name: "Biomedica Oriental SRL",
        wins: 11,
        share: 0.22,
        last_award_at: "2026-02-18T12:30:00Z",
        dominance_signal: "media",
      },
      {
        supplier_name: "Sistemas Hospitalarios del Plata",
        wins: 8,
        share: 0.16,
        last_award_at: "2026-01-27T09:45:00Z",
        dominance_signal: "media",
      },
      {
        supplier_name: "Equipos Clinicos Integrados",
        wins: 4,
        share: 0.08,
        last_award_at: "2025-11-30T15:15:00Z",
        dominance_signal: "baja",
      },
    ],
    dependency_hotspots: [
      {
        organization: "Hospital Pereira Rossell",
        category: "Monitores multiparamétricos",
        top_supplier: "Tecnologia Medica del Sur SAS",
        top_supplier_share: 0.71,
        warning: "Dependencia alta de un solo proveedor en categoría crítica.",
      },
      {
        organization: "MSP - Red de CTI",
        category: "Bombas de infusión",
        top_supplier: "Biomedica Oriental SRL",
        top_supplier_share: 0.62,
        warning: "Baja rotación de adjudicatarios en los últimos 18 meses.",
      },
    ],
    product_reading: {
      historical_fact: "Se observa concentración persistente en 2 proveedores para 68% de adjudicaciones del período.",
      interpretative_signal: "Mercado con incumbencia relevante y barreras de entrada técnicas/documentales.",
      commercial_warning: "La concentración observada no implica irregularidad; sí sugiere presión competitiva para nuevos entrantes.",
    },
    commercial_warnings: [
      "Mercado concentrado en pocas firmas para categorías de alta especificidad técnica.",
      "Incumbente dominante en organismos de alta demanda recurrente.",
      "Poca rotación reciente de adjudicatarios en subcategorías críticas.",
    ],
    disclaimers: [
      "La concentración histórica observada no constituye prueba de colusión o irregularidad.",
      "Esta lectura es una señal comercial orientativa y depende de cobertura/calidad de los datos analizados.",
    ],
  };

  window.CompetitorConcentrationLabV1MockData = {
    getDemoPayload() {
      return structuredClone(DEMO_PAYLOAD);
    },
  };
})();
