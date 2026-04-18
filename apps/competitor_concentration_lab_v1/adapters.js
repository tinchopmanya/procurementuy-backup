(function initCompetitorConcentrationV1Adapters() {
  function text(value, fallback = "Sin dato") {
    const normalized = value === null || value === undefined ? "" : String(value).trim();
    return normalized || fallback;
  }

  function number(value, fallback = null) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : fallback;
  }

  function pct(value) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }

  function levelTone(value) {
    const normalized = text(value, "insufficient").toLowerCase();
    if (normalized === "high") return "risk";
    if (normalized === "medium") return "watch";
    if (normalized === "low") return "ok";
    return "watch";
  }

  function levelLabel(value) {
    const normalized = text(value, "insufficient").toLowerCase();
    if (normalized === "high") return "alta";
    if (normalized === "medium") return "media";
    if (normalized === "low") return "baja";
    return "insuficiente";
  }

  function coverageLabel(value) {
    const normalized = text(value, "insufficient").toLowerCase();
    if (normalized === "sufficient") return "suficiente";
    if (normalized === "partial") return "parcial";
    return "insuficiente";
  }

  function adaptCompetitorConcentration(raw) {
    const summary = raw?.concentration_summary || {};
    const coverage = raw?.coverage || {};
    const topSuppliers = Array.isArray(raw?.top_suppliers) ? raw.top_suppliers : [];

    return {
      meta: {
        generated_at: text(raw?.meta?.generated_at),
        tender_id: text(raw?.meta?.tender_id, ""),
        tender_title: text(raw?.meta?.tender_title, ""),
        organization_scope: text(raw?.meta?.organization_scope),
        window_months: Number(raw?.meta?.window_months || coverage?.window_months || 24),
      },
      summary: {
        level: text(summary.level, "insufficient"),
        level_label: levelLabel(summary.level),
        level_tone: levelTone(summary.level),
        metric_basis: text(summary.metric_basis, "count"),
        total_awards_considered: Number(summary.total_awards_considered || 0),
        total_amount_uyu: number(summary.total_amount_uyu, null),
        supplier_count: Number(summary.supplier_count || 0),
        top_1_share: pct(summary.top_1_share),
        top_3_share: pct(summary.top_3_share),
        top_5_share: pct(summary.top_5_share),
      },
      top_suppliers: topSuppliers.map((item) => ({
        supplier_view_id: text(item?.supplier_view_id, ""),
        entity_id: text(item?.entity_id, ""),
        supplier_tax_id: text(item?.supplier_tax_id, ""),
        supplier_name: text(item?.supplier_name),
        awards_count: Number(item?.awards_count || 0),
        amount_uyu: number(item?.amount_uyu, null),
        share_amount_pct: pct(item?.share_amount_pct),
        share_count_pct: pct(item?.share_count_pct),
        latest_award_at: text(item?.latest_award_at, ""),
        latest_source_url: text(item?.latest_source_url, ""),
      })),
      coverage: {
        status: text(coverage.status, "insufficient"),
        status_label: coverageLabel(coverage.status),
        window_months: Number(coverage.window_months || 24),
        organization_filter_applied: Boolean(coverage.organization_filter_applied),
        amount_coverage_ratio: pct(coverage.amount_coverage_ratio),
        awards_with_amount: Number(coverage.awards_with_amount || 0),
        awards_without_amount: Number(coverage.awards_without_amount || 0),
      },
      warnings: Array.isArray(raw?.warnings) ? raw.warnings.map((item) => text(item)) : [],
      disclaimers: Array.isArray(raw?.disclaimers) ? raw.disclaimers.map((item) => text(item)) : [],
      actions: {
        product_href: text(raw?.actions?.product_href, ""),
        graph_href: text(raw?.actions?.graph_href, ""),
      },
      flags: {
        no_data: Number(summary.total_awards_considered || 0) === 0,
      },
    };
  }

  window.CompetitorConcentrationV1Adapters = {
    adaptCompetitorConcentration,
  };
})();
