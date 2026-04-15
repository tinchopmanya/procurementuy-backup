(function initImportCostEstimatorV1Adapters() {
  function text(value, fallback = "Sin dato") {
    const normalized = value === null || value === undefined ? "" : String(value).trim();
    return normalized || fallback;
  }

  function number(value, fallback = 0) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : fallback;
  }

  function percentage(value, fallback = 0) {
    return number(value, fallback);
  }

  function viabilityTone(status) {
    const normalized = text(status, "ajustado").toLowerCase();
    if (normalized === "viable") return "ok";
    if (normalized === "riesgoso") return "risk";
    return "watch";
  }

  function qualityTone(level) {
    const normalized = text(level, "parcial").toLowerCase();
    if (normalized === "fuerte") return "ok";
    if (normalized === "parcial") return "watch";
    return "risk";
  }

  function adaptContext(raw) {
    const ctx = raw?.product_context || {};
    return {
      product_name: text(ctx.product_name),
      short_description: text(ctx.short_description),
      ncm_code: text(ctx.ncm_code),
      category: text(ctx.category),
      origin_country: text(ctx.origin_country),
      quantity: Math.max(0, number(ctx.quantity, 0)),
      unit: text(ctx.unit, "unidad"),
      estimated_fob_unit_price_usd: number(ctx.estimated_fob_unit_price_usd, 0),
    };
  }

  function adaptAssumptions(raw) {
    const assumptions = raw?.assumptions || {};
    return {
      tariff_rate_pct: percentage(assumptions.tariff_rate_pct, 0),
      vat_rate_pct: percentage(assumptions.vat_rate_pct, 0),
      logistics_rate_pct: percentage(assumptions.logistics_rate_pct, 0),
      insurance_rate_pct: percentage(assumptions.insurance_rate_pct, 0),
      customs_fees_rate_pct: percentage(assumptions.customs_fees_rate_pct, 0),
      procurement_benchmark_unit_price_uyu: number(assumptions.procurement_benchmark_unit_price_uyu, 0),
      quality_level: text(assumptions.quality_level, "parcial"),
      quality_tone: qualityTone(assumptions.quality_level),
    };
  }

  function adaptBreakdown(raw) {
    const breakdown = raw?.cost_breakdown || {};
    return {
      base_cost_total_usd: number(breakdown.base_cost_total_usd, 0),
      tariffs_estimated_usd: number(breakdown.tariffs_estimated_usd, 0),
      taxes_estimated_usd: number(breakdown.taxes_estimated_usd, 0),
      logistics_estimated_usd: number(breakdown.logistics_estimated_usd, 0),
      insurance_estimated_usd: number(breakdown.insurance_estimated_usd, 0),
      customs_fees_estimated_usd: number(breakdown.customs_fees_estimated_usd, 0),
      landed_cost_total_usd: number(breakdown.landed_cost_total_usd, 0),
    };
  }

  function adaptCommercial(raw) {
    const commercial = raw?.commercial_result || {};
    return {
      landed_cost_unit_uyu: number(commercial.landed_cost_unit_uyu, 0),
      benchmark_unit_uyu: number(commercial.benchmark_unit_uyu, 0),
      apparent_margin_band_pct: {
        min: percentage(commercial?.apparent_margin_band_pct?.min, 0),
        max: percentage(commercial?.apparent_margin_band_pct?.max, 0),
      },
      viability_status: text(commercial.viability_status, "ajustado"),
      viability_tone: viabilityTone(commercial.viability_status),
      viability_score: Math.max(0, Math.min(100, number(commercial.viability_score, 0))),
      rationale: text(commercial.rationale, "Sin racional disponible."),
    };
  }

  function adaptActions() {
    return {
      product_v2_href: "/product-v2/#/tenders",
      graph_v1_href: "/graph-v1/",
      notes: ["Links conceptuales para revisión. Integración global pendiente en desktop."],
    };
  }

  function adaptImportCostEstimator(raw) {
    const meta = raw?.meta || {};
    const context = adaptContext(raw);
    const assumptions = adaptAssumptions(raw);
    const breakdown = adaptBreakdown(raw);
    const commercial = adaptCommercial(raw);

    return {
      meta: {
        generated_at: text(meta.generated_at),
        quote_currency: text(meta.quote_currency, "USD"),
        settlement_currency: text(meta.settlement_currency, "UYU"),
        fx_rate_reference: number(meta.fx_rate_reference, 0),
      },
      context,
      assumptions,
      breakdown,
      commercial,
      quality_warnings: Array.isArray(raw?.quality_warnings) ? raw.quality_warnings.map((item) => text(item)) : [],
      disclaimers: Array.isArray(raw?.disclaimers) ? raw.disclaimers.map((item) => text(item)) : [],
      actions: adaptActions(),
      flags: {
        partial_coverage: assumptions.quality_tone !== "ok",
      },
    };
  }

  window.ImportCostEstimatorV1Adapters = {
    adaptImportCostEstimator,
  };
})();
