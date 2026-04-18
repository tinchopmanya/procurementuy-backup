(function initAwardPriceBenchmarkV1Adapters() {
  function text(value, fallback = "Sin dato") {
    const normalized = value === null || value === undefined ? "" : String(value).trim();
    return normalized || fallback;
  }

  function number(value, fallback = null) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : fallback;
  }

  function toneForConfidence(level) {
    const normalized = text(level, "insufficient").toLowerCase();
    if (normalized === "strong") return "ok";
    if (normalized === "partial") return "watch";
    return "risk";
  }

  function labelForConfidence(level) {
    const normalized = text(level, "insufficient").toLowerCase();
    if (normalized === "strong") return "fuerte";
    if (normalized === "partial") return "parcial";
    return "insuficiente";
  }

  function adaptSeries(raw) {
    return Array.isArray(raw?.historical_series)
      ? raw.historical_series.map((row) => ({
          award_id: text(row?.award_id, ""),
          ocid: text(row?.ocid, ""),
          date: text(row?.date),
          award_price_uyu: number(row?.award_price_uyu, null),
          supplier: text(row?.supplier),
          supplier_tax_id: text(row?.supplier_tax_id, ""),
          organization: text(row?.organization),
          source_url: text(row?.source_url, ""),
        }))
      : [];
  }

  function adaptAwardPriceBenchmark(raw) {
    const summary = raw?.benchmark_summary || {};
    const coverage = raw?.coverage || {};
    const series = adaptSeries(raw);

    return {
      meta: {
        generated_at: text(raw?.meta?.generated_at),
        currency: text(raw?.meta?.currency, "UYU"),
        criteria_label: text(raw?.meta?.criteria_label),
        organization_scope: text(raw?.meta?.organization_scope),
        tender_title: text(raw?.meta?.tender_title, ""),
        window_months: Number(raw?.meta?.window_months || coverage?.window_months || 24),
      },
      summary: {
        sample_size: Number(summary.sample_size || 0),
        min_price_uyu: number(summary.min_price_uyu, null),
        median_price_uyu: number(summary.median_price_uyu, null),
        average_price_uyu: number(summary.average_price_uyu, null),
        max_price_uyu: number(summary.max_price_uyu, null),
        latest_price_uyu: number(summary.latest_price_uyu, null),
        latest_award_at: text(summary.latest_award_at, ""),
        latest_supplier: text(summary.latest_supplier),
        latest_organization: text(summary.latest_organization),
        confidence: text(summary.confidence, "insufficient"),
        confidence_label: labelForConfidence(summary.confidence),
        confidence_tone: toneForConfidence(summary.confidence),
      },
      coverage: {
        confidence: text(coverage.confidence, "insufficient"),
        confidence_label: labelForConfidence(coverage.confidence),
        confidence_tone: toneForConfidence(coverage.confidence),
        comparability: text(coverage.comparability, "insufficient"),
        organization_filter_applied: Boolean(coverage.organization_filter_applied),
        supplier_filter_applied: Boolean(coverage.supplier_filter_applied),
        window_months: Number(coverage.window_months || 24),
        sample_size: Number(coverage.sample_size || 0),
        sample_size_threshold: Number(coverage.sample_size_threshold || 5),
        basis: Array.isArray(coverage.basis) ? coverage.basis.map((item) => text(item)) : [],
      },
      historical_series: series,
      warnings: Array.isArray(raw?.warnings) ? raw.warnings.map((item) => text(item)) : [],
      disclaimers: Array.isArray(raw?.disclaimers) ? raw.disclaimers.map((item) => text(item)) : [],
      actions: {
        tender_href: text(raw?.actions?.tender_href, ""),
        supplier_href: text(raw?.actions?.supplier_href, ""),
      },
      flags: {
        low_sample: Number(summary.sample_size || 0) < Number(coverage.sample_size_threshold || 5),
        no_data: Number(summary.sample_size || 0) === 0,
      },
    };
  }

  window.AwardPriceBenchmarkV1Adapters = {
    adaptAwardPriceBenchmark,
  };
})();
