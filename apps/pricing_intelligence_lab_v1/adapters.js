(function initPricingIntelligenceV1Adapters() {
  function text(value, fallback = "Sin dato") {
    const normalized = value === null || value === undefined ? "" : String(value).trim();
    return normalized || fallback;
  }

  function maybeNumber(value) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }

  function number(value, fallback = 0) {
    const parsed = maybeNumber(value);
    return parsed === null ? fallback : parsed;
  }

  function toneForLevel(level) {
    const normalized = text(level, "insufficient").toLowerCase();
    if (normalized === "strong" || normalized === "high") return "ok";
    if (normalized === "partial" || normalized === "medium") return "watch";
    return "risk";
  }

  function labelForLevel(level) {
    const normalized = text(level, "insufficient").toLowerCase();
    if (normalized === "strong" || normalized === "high") return "fuerte";
    if (normalized === "partial" || normalized === "medium") return "parcial";
    return "insuficiente";
  }

  function adaptMeta(raw) {
    const meta = raw?.meta || {};
    return {
      generated_at: text(meta.generated_at),
      tender_id: text(meta.tender_id, ""),
      context_label: text(meta.context_label, "Pricing intelligence"),
      organization_name: text(meta.organization_name, ""),
      window_months: number(meta.window_months, 24),
      sources_used: Array.isArray(meta.sources_used) ? meta.sources_used.map((item) => text(item)) : [],
    };
  }

  function adaptSummary(raw) {
    const summary = raw?.pricing_summary || {};
    return {
      confidence: text(summary.confidence, "insufficient"),
      confidence_label: labelForLevel(summary.confidence),
      confidence_tone: toneForLevel(summary.confidence),
      sample_size: number(summary.sample_size, 0),
      benchmark_min_price: maybeNumber(summary.benchmark_min_price),
      benchmark_median_price: maybeNumber(summary.benchmark_median_price),
      benchmark_max_price: maybeNumber(summary.benchmark_max_price),
      benchmark_currency: text(summary.benchmark_currency, "UYU"),
      import_proxy_min_value: maybeNumber(summary.import_proxy_min_value),
      import_proxy_median_value: maybeNumber(summary.import_proxy_median_value),
      import_proxy_max_value: maybeNumber(summary.import_proxy_max_value),
      import_proxy_currency: text(summary.import_proxy_currency, "USD"),
      comparability: text(summary.comparability, "insufficient"),
      comparability_label: labelForLevel(summary.comparability),
      comparability_tone: toneForLevel(summary.comparability),
      notes: Array.isArray(summary.notes) ? summary.notes.map((item) => text(item)) : [],
    };
  }

  function adaptBenchmarkContext(raw) {
    const benchmark = raw?.benchmark_context || {};
    return {
      coverage: text(benchmark.coverage, "insufficient"),
      coverage_label: labelForLevel(benchmark.coverage),
      coverage_tone: toneForLevel(benchmark.coverage),
      sample_size: number(benchmark.sample_size, 0),
      same_organization_matches: number(benchmark.same_organization_matches, 0),
      reference_award_price: maybeNumber(benchmark.reference_award_price),
      currency: text(benchmark.currency, "UYU"),
      warnings: Array.isArray(benchmark.warnings) ? benchmark.warnings.map((item) => text(item)) : [],
    };
  }

  function adaptConcentrationContext(raw) {
    const concentration = raw?.concentration_context || {};
    const topSuppliers = Array.isArray(concentration.top_suppliers)
      ? concentration.top_suppliers.map((item) => ({
          supplier: text(item?.supplier),
          awards_count: number(item?.awards_count, 0),
          amount_uyu: maybeNumber(item?.amount_uyu),
          share_amount_pct: maybeNumber(item?.share_amount_pct) ?? 0,
          share_count_pct: maybeNumber(item?.share_count_pct) ?? 0,
        }))
      : [];

    return {
      coverage: text(concentration.coverage, "insufficient"),
      coverage_label: labelForLevel(concentration.coverage),
      coverage_tone: toneForLevel(concentration.coverage),
      sample_size: number(concentration.sample_size, 0),
      supplier_count: number(concentration.supplier_count, 0),
      top_1_share: maybeNumber(concentration.top_1_share) ?? 0,
      top_3_share: maybeNumber(concentration.top_3_share) ?? 0,
      notes: Array.isArray(concentration.notes) ? concentration.notes.map((item) => text(item)) : [],
      top_suppliers: topSuppliers,
    };
  }

  function adaptImportCostContext(raw) {
    const context = raw?.import_cost_context || {};
    return {
      coverage: text(context.coverage, "insufficient"),
      coverage_label: labelForLevel(context.coverage),
      coverage_tone: toneForLevel(context.coverage),
      sample_size: number(context.sample_size, 0),
      currency: text(context.currency, "USD"),
      origin_countries: Array.isArray(context.origin_countries) ? context.origin_countries.map((item) => text(item)) : [],
      ncm_codes: Array.isArray(context.ncm_codes) ? context.ncm_codes.map((item) => text(item)) : [],
      warnings: Array.isArray(context.warnings) ? context.warnings.map((item) => text(item)) : [],
    };
  }

  function adaptCoverage(raw) {
    const coverage = raw?.coverage || {};
    return {
      coverage: text(coverage.coverage, "insufficient"),
      coverage_label: labelForLevel(coverage.coverage),
      coverage_tone: toneForLevel(coverage.coverage),
      sources_available: Array.isArray(coverage.sources_available) ? coverage.sources_available.map((item) => text(item)) : [],
      sources_missing: Array.isArray(coverage.sources_missing) ? coverage.sources_missing.map((item) => text(item)) : [],
      notes: Array.isArray(coverage.notes) ? coverage.notes.map((item) => text(item)) : [],
    };
  }

  function adaptActions(raw) {
    return {
      product_v2_href: text(raw?.actions?.product_v2_href, "/product-v2/#/tenders"),
      award_price_benchmark_href: text(raw?.actions?.award_price_benchmark_href, ""),
      import_cost_estimator_href: text(raw?.actions?.import_cost_estimator_href, ""),
      graph_v1_href: "/graph-v1/",
    };
  }

  function adaptPricingIntelligence(raw) {
    const summary = adaptSummary(raw);
    const benchmark = adaptBenchmarkContext(raw);
    const concentration = adaptConcentrationContext(raw);
    const importCost = adaptImportCostContext(raw);
    const coverage = adaptCoverage(raw);

    return {
      meta: adaptMeta(raw),
      summary,
      benchmark,
      concentration,
      import_cost: importCost,
      coverage,
      warnings: Array.isArray(raw?.warnings) ? raw.warnings.map((item) => text(item)) : [],
      disclaimers: Array.isArray(raw?.disclaimers) ? raw.disclaimers.map((item) => text(item)) : [],
      actions: adaptActions(raw),
      flags: {
        insufficient: coverage.coverage === "insufficient",
        benchmark_available: benchmark.sample_size > 0,
        import_available: importCost.sample_size > 0,
        concentration_available: concentration.sample_size > 0,
      },
    };
  }

  window.PricingIntelligenceV1Adapters = {
    adaptPricingIntelligence,
  };
})();
