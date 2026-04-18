(function initAwardPriceBenchmarkLabV1MockData() {
  const DEMO_PAYLOAD = {
    meta: {
      generated_at: "2026-04-15T16:10:00Z",
      currency: "UYU",
      organization_scope: "ASSE + MSP",
      criteria_label: "Monitores multiparametricos",
      window_months: 24,
    },
    benchmark_summary: {
      sample_size: 5,
      min_price_uyu: 192000,
      median_price_uyu: 229000,
      average_price_uyu: 223640,
      max_price_uyu: 281000,
      latest_price_uyu: 238500,
      latest_award_at: "2026-03-10T00:00:00Z",
      latest_supplier: "Tecnologia Medica del Sur SAS",
      latest_organization: "ASSE",
      confidence: "strong",
    },
    historical_series: [
      { date: "2024-03-15T00:00:00Z", award_price_uyu: 198000, supplier: "Biomedica Oriental SRL", organization: "MSP", source_url: "https://example.test/demo/1" },
      { date: "2024-08-20T00:00:00Z", award_price_uyu: 214500, supplier: "Sistemas Hospitalarios del Plata", organization: "ASSE", source_url: "https://example.test/demo/2" },
      { date: "2025-01-10T00:00:00Z", award_price_uyu: 226000, supplier: "Tecnologia Medica del Sur SAS", organization: "ASSE", source_url: "https://example.test/demo/3" },
      { date: "2025-07-28T00:00:00Z", award_price_uyu: 241200, supplier: "Tecnologia Medica del Sur SAS", organization: "MSP", source_url: "https://example.test/demo/4" },
      { date: "2026-03-10T00:00:00Z", award_price_uyu: 238500, supplier: "Tecnologia Medica del Sur SAS", organization: "ASSE", source_url: "https://example.test/demo/5" },
    ],
    coverage: {
      confidence: "strong",
      comparability: "organization_scoped",
      organization_filter_applied: true,
      supplier_filter_applied: false,
      window_months: 24,
      sample_size: 5,
      sample_size_threshold: 5,
      basis: ["award_history.amount_uyu", "buyer_name exacto", "ventana_24_meses"],
    },
    warnings: [
      "La comparabilidad depende de especificaciones tecnicas y condiciones de servicio incluidas en cada adjudicacion.",
      "Muestra historica acotada; usar como referencia orientativa, no como prediccion exacta.",
    ],
    disclaimers: [
      "Benchmark historico observado: no implica precio optimo universal.",
      "Interpretacion prudente: no es pricing engine definitivo ni prediccion exacta.",
    ],
    actions: {
      tender_href: "/product-v2/#/tender/arce-current-calls:product-1",
      supplier_href: "/supplier-v2/?rut=216684990015",
    },
  };

  window.AwardPriceBenchmarkLabV1MockData = {
    getDemoPayload() {
      return structuredClone(DEMO_PAYLOAD);
    },
  };
})();
