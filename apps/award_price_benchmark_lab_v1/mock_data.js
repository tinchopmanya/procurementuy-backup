(function initAwardPriceBenchmarkLabV1MockData() {
  const DEMO_PAYLOAD = {
    meta: {
      generated_at: "2026-04-15T16:10:00Z",
      period: "2024-01 a 2026-03",
      currency: "UYU",
      category: "Monitores multiparamétricos",
      organization_scope: "ASSE + MSP",
    },
    benchmark_summary: {
      reference_award_price: 238500,
      min_price: 192000,
      median_price: 229000,
      max_price: 281000,
      reference_supplier: "Tecnologia Medica del Sur SAS",
      reference_organization: "ASSE",
      data_quality: "fuerte",
    },
    historical_series: [
      { date: "2024-03-15", award_price: 198000, supplier: "Biomedica Oriental SRL", organization: "MSP" },
      { date: "2024-08-20", award_price: 214500, supplier: "Sistemas Hospitalarios del Plata", organization: "ASSE" },
      { date: "2025-01-10", award_price: 226000, supplier: "Tecnologia Medica del Sur SAS", organization: "ASSE" },
      { date: "2025-07-28", award_price: 241200, supplier: "Tecnologia Medica del Sur SAS", organization: "MSP" },
      { date: "2026-03-10", award_price: 238500, supplier: "Tecnologia Medica del Sur SAS", organization: "ASSE" },
    ],
    interpretation: {
      stability_signal: "estable",
      spread_pct: 0.21,
      variation_recent_pct: 0.055,
      narrative: "El benchmark luce relativamente estable con presión leve al alza y dispersión moderada en eventos comparables.",
    },
    commercial_use: {
      target_price: 245000,
      benchmark_price: 238500,
      status: "ajustado",
      score: 64,
      recommendation: "Se puede competir, pero requiere gestión fina de margen y propuesta de valor técnico para no salir de rango.",
    },
    quality_warnings: [
      "La comparabilidad depende de especificaciones técnicas y condiciones de servicio incluidas en cada adjudicación.",
      "Muestra histórica acotada; usar como referencia orientativa, no como predicción exacta.",
    ],
    disclaimers: [
      "Benchmark histórico observado: no implica precio óptimo universal.",
      "Interpretación comercial prudente: no es pricing engine definitivo ni predicción exacta.",
    ],
  };

  window.AwardPriceBenchmarkLabV1MockData = {
    getDemoPayload() {
      return structuredClone(DEMO_PAYLOAD);
    },
  };
})();
