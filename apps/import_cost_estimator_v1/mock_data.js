(function initImportCostEstimatorV1MockData() {
  const DEMO_PAYLOAD = {
    meta: {
      generated_at: "2026-04-15T12:00:00Z",
      quote_currency: "USD",
      settlement_currency: "UYU",
      fx_rate_reference: 41.5,
    },
    product_context: {
      product_name: "Bomba de infusión hospitalaria",
      short_description: "Equipo médico de precisión para terapia intensiva",
      ncm_code: "9018.90.99",
      category: "Equipamiento médico",
      origin_country: "China",
      quantity: 40,
      unit: "unidad",
      estimated_fob_unit_price_usd: 1750,
    },
    assumptions: {
      tariff_rate_pct: 0.1,
      vat_rate_pct: 0.22,
      logistics_rate_pct: 0.08,
      insurance_rate_pct: 0.015,
      customs_fees_rate_pct: 0.025,
      procurement_benchmark_unit_price_uyu: 98750,
      quality_level: "parcial",
    },
    cost_breakdown: {
      base_cost_total_usd: 70000,
      tariffs_estimated_usd: 7000,
      taxes_estimated_usd: 15400,
      logistics_estimated_usd: 5600,
      insurance_estimated_usd: 1050,
      customs_fees_estimated_usd: 1750,
      landed_cost_total_usd: 100800,
    },
    commercial_result: {
      landed_cost_unit_uyu: 104580,
      benchmark_unit_uyu: 98750,
      apparent_margin_band_pct: {
        min: -0.06,
        max: 0.03,
      },
      viability_status: "riesgoso",
      viability_score: 38,
      rationale: "El costo landed estimado supera el benchmark de procurement en la mayoría de escenarios de sensibilidad.",
    },
    quality_warnings: [
      "NCM asumido por categoría; diferencias de clasificación pueden alterar tributos.",
      "Logística e insurance son proxies de mercado y pueden variar por volumen, Incoterm y ventana de compra.",
    ],
    disclaimers: [
      "No representa una liquidación aduanera exacta ni cálculo fiscal definitivo.",
      "Estimación orientativa sujeta a NCM, régimen aplicable y costos logísticos reales.",
    ],
  };

  window.ImportCostEstimatorV1MockData = {
    getDemoPayload() {
      return structuredClone(DEMO_PAYLOAD);
    },
  };
})();
