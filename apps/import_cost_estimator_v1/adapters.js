(function initImportCostEstimatorV1Adapters() {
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

  function adaptSummary(raw) {
    const summary = raw?.cost_proxy_summary || {};
    return {
      sample_size: number(summary.sample_size, 0),
      min_reference_value: maybeNumber(summary.min_reference_value),
      median_reference_value: maybeNumber(summary.median_reference_value),
      average_reference_value: maybeNumber(summary.average_reference_value),
      max_reference_value: maybeNumber(summary.max_reference_value),
      confidence: text(summary.confidence, "insufficient"),
      confidence_label: labelForConfidence(summary.confidence),
      confidence_tone: toneForConfidence(summary.confidence),
      matching_strength: text(summary.matching_strength, summary.confidence),
      matching_strength_label: labelForConfidence(summary.matching_strength),
      matching_strength_tone: toneForConfidence(summary.matching_strength),
      unit_label: text(summary.unit_label, "proxy"),
      origin_countries: Array.isArray(summary.origin_countries) ? summary.origin_countries.map((item) => text(item)) : [],
      ncm_codes: Array.isArray(summary.ncm_codes) ? summary.ncm_codes.map((item) => text(item)) : [],
    };
  }

  function adaptContext(raw) {
    const context = raw?.observed_import_context || {};
    return {
      item_label: text(context.item_label),
      ncm_codes: Array.isArray(context.ncm_codes) ? context.ncm_codes.map((item) => text(item)) : [],
      origin_countries: Array.isArray(context.origin_countries) ? context.origin_countries.map((item) => text(item)) : [],
      incoterms: Array.isArray(context.incoterms) ? context.incoterms.map((item) => text(item)) : [],
      matched_terms: Array.isArray(context.matched_terms) ? context.matched_terms.map((item) => text(item)) : [],
      documents_considered: number(context.documents_considered, 0),
      evidence_count: number(context.evidence_count, 0),
    };
  }

  function adaptSeries(raw) {
    const items = Array.isArray(raw?.reference_series)
      ? raw.reference_series
          .map((row) => ({
            observed_at: text(row?.observed_at),
            reference_value: maybeNumber(row?.reference_value),
            currency: text(row?.currency, "USD"),
            incoterm: text(row?.incoterm, ""),
            origin_country: text(row?.origin_country, ""),
            document_id: text(row?.document_id, ""),
            page: maybeNumber(row?.page),
            snippet: text(row?.snippet, ""),
            source_type: text(row?.source_type, ""),
            source_url: text(row?.source_url, ""),
          }))
          .filter((row) => row.reference_value !== null)
      : [];

    return {
      items,
      flags: {
        empty: items.length === 0,
      },
    };
  }

  function adaptCoverage(raw) {
    const coverage = raw?.coverage || {};
    const level = text(coverage.coverage, "insufficient").toLowerCase();
    const matching = text(coverage.matching_strength, level).toLowerCase();
    return {
      level,
      label: labelForConfidence(level),
      tone: toneForConfidence(level),
      matching_strength: matching,
      matching_label: labelForConfidence(matching),
      matching_tone: toneForConfidence(matching),
      documents_considered: number(coverage.documents_considered, 0),
      parsed_documents: number(coverage.parsed_documents, 0),
      matched_evidence_count: number(coverage.matched_evidence_count, 0),
      notes: Array.isArray(coverage.notes) ? coverage.notes.map((item) => text(item)) : [],
    };
  }

  function adaptMeta(raw) {
    const meta = raw?.meta || {};
    return {
      generated_at: text(meta.generated_at),
      proxy_scope: text(meta.proxy_scope, "tender_document_context"),
      tender_id: text(meta.tender_id, ""),
      context_label: text(meta.context_label, "Import cost proxy"),
      organization_name: text(meta.organization_name, ""),
      matching_basis: text(meta.matching_basis, "document_observed_import_context"),
      currency: text(meta.currency, "USD"),
    };
  }

  function adaptActions(raw) {
    return {
      product_v2_href: text(raw?.actions?.product_v2_href, "/product-v2/#/tenders"),
      award_price_benchmark_href: text(raw?.actions?.award_price_benchmark_href, ""),
      graph_v1_href: "/graph-v1/",
    };
  }

  function adaptWarnings(raw) {
    return Array.isArray(raw?.warnings) ? raw.warnings.map((item) => text(item)) : [];
  }

  function adaptDisclaimers(raw) {
    return Array.isArray(raw?.disclaimers) ? raw.disclaimers.map((item) => text(item)) : [];
  }

  function adaptImportCostEstimator(raw) {
    const summary = adaptSummary(raw);
    const context = adaptContext(raw);
    const coverage = adaptCoverage(raw);

    return {
      meta: adaptMeta(raw),
      summary,
      context,
      series: adaptSeries(raw),
      coverage,
      warnings: adaptWarnings(raw),
      disclaimers: adaptDisclaimers(raw),
      actions: adaptActions(raw),
      flags: {
        insufficient: coverage.level === "insufficient",
        no_series: summary.sample_size === 0,
        weak_matching: coverage.matching_strength !== "strong",
      },
    };
  }

  window.ImportCostEstimatorV1Adapters = {
    adaptImportCostEstimator,
  };
})();
