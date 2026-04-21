(function initPricingIntelligenceV1MockData() {
  const DEMO_DATA = {
    meta: {
      generated_at: "2026-04-18T13:00:00Z",
      tender_id: "demo-pricing-tender",
      context_label: "Monitor multiparametrico UCI",
      organization_name: "ASSE",
      window_months: 24,
      sources_used: ["award_price_benchmark", "concentration_context", "import_cost_proxy"],
    },
    pricing_summary: {
      confidence: "partial",
      sample_size: 8,
      benchmark_min_price: 182000,
      benchmark_median_price: 231500,
      benchmark_max_price: 259000,
      benchmark_currency: "UYU",
      import_proxy_min_value: 4500,
      import_proxy_median_value: 4820,
      import_proxy_max_value: 5200,
      import_proxy_currency: "USD",
      comparability: "partial",
      notes: [
        "Fuentes usadas: award_price_benchmark, concentration_context, import_cost_proxy.",
        "No devuelve target price exacto ni recomendacion automatica de oferta.",
        "La lectura depende de benchmark historico mas contexto importador parcial.",
      ],
    },
    benchmark_context: {
      coverage: "strong",
      sample_size: 8,
      same_organization_matches: 6,
      reference_award_price: 231500,
      currency: "UYU",
      warnings: [],
    },
    concentration_context: {
      coverage: "medium",
      sample_size: 8,
      supplier_count: 4,
      top_1_share: 0.42,
      top_3_share: 0.89,
      notes: ["La muestra comparable muestra concentracion descriptiva moderada."],
      top_suppliers: [
        { supplier: "Tecnologia Medica del Sur SAS", awards_count: 3, amount_uyu: 690000, share_amount_pct: 0.42, share_count_pct: 0.38 },
        { supplier: "Biomedica Oriental SRL", awards_count: 2, amount_uyu: 420000, share_amount_pct: 0.26, share_count_pct: 0.25 },
        { supplier: "Sistemas Hospitalarios del Plata", awards_count: 2, amount_uyu: 360000, share_amount_pct: 0.22, share_count_pct: 0.25 },
      ],
    },
    import_cost_context: {
      coverage: "partial",
      sample_size: 3,
      currency: "USD",
      origin_countries: ["China"],
      ncm_codes: ["9018.90.99"],
      warnings: ["El proxy importador es parcial; sirve como contexto, no como costo real."],
    },
    coverage: {
      coverage: "partial",
      sources_available: ["award_price_benchmark", "concentration_context", "import_cost_proxy"],
      sources_missing: [],
      notes: ["La concentracion observada puede afectar la interpretacion del benchmark historico."],
    },
    warnings: [
      "El proxy importador es parcial; sirve como contexto, no como costo real.",
    ],
    disclaimers: [
      "Pricing intelligence v1 resume contexto observable de pricing; no es un pricing engine.",
      "No devuelve precio objetivo exacto ni recomendacion automatica de oferta final.",
      "Las fuentes pueden tener cobertura parcial o contradicciones; leer siempre benchmark, concentracion e import proxy en conjunto.",
    ],
    actions: {
      product_v2_href: "/product-v2/#/tenders/demo-pricing-tender",
      award_price_benchmark_href: "/award-price-benchmark-v1/?tender_id=demo-pricing-tender&mode=live",
      import_cost_estimator_href: "/import-cost-estimator-v1/?tender_id=demo-pricing-tender&mode=live",
    },
  };

  window.PricingIntelligenceLabV1MockData = {
    getDemoPayload() {
      return structuredClone(DEMO_DATA);
    },
  };
})();
