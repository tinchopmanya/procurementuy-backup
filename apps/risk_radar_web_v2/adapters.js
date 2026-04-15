(function initRiskRadarV2Adapters() {
  function text(value, fallback = "Sin dato") {
    const normalized = value === null || value === undefined ? "" : String(value).trim();
    return normalized || fallback;
  }

  function nullableText(value) {
    const normalized = value === null || value === undefined ? "" : String(value).trim();
    return normalized || null;
  }

  function asArray(value) {
    return Array.isArray(value) ? value : [];
  }

  function number(value, fallback = 0) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : fallback;
  }

  function normalizedSeverity(value) {
    const severity = text(value, "media").toLowerCase();
    if (["alta", "media", "baja"].includes(severity)) return severity;
    return "media";
  }

  function normalizedCoverage(value) {
    const coverage = text(value, "incompleta").toLowerCase();
    if (["suficiente", "parcial", "incompleta"].includes(coverage)) return coverage;
    return "incompleta";
  }

  function normalizedRiskType(value) {
    const riskType = text(value, "evidencia_incompleta").toLowerCase();
    const catalog = new Set([
      "multa_penalidad",
      "garantia",
      "plazo",
      "requisito_excluyente",
      "evidencia_incompleta",
      "condicion_comercial",
    ]);
    return catalog.has(riskType) ? riskType : "evidencia_incompleta";
  }

  function adaptRiskItem(raw) {
    const tenderId = text(raw?.tender_id, "sin-tender-id");
    const riskType = normalizedRiskType(raw?.primary_risk_type);
    const severity = normalizedSeverity(raw?.severity);
    const coverage = normalizedCoverage(raw?.coverage_status);
    const traceability = raw?.traceability || {};

    return {
      tender_id: tenderId,
      tender_title: text(raw?.tender_title, "Licitación sin título"),
      org_name: text(raw?.org_name, "Organismo sin dato"),
      published_at: nullableText(raw?.published_at),
      deadline_at: nullableText(raw?.deadline_at),
      risk_score: Math.max(0, Math.min(100, number(raw?.risk_score, 0))),
      primary_risk_type: riskType,
      severity,
      coverage_status: coverage,
      traceability: {
        reason_codes: asArray(traceability.reason_codes).map((item) => text(item, "sin_codigo")),
        best_snippet: nullableText(traceability.best_snippet),
        source_label: nullableText(traceability.source_label),
        page_from: traceability.page_from ?? null,
      },
      actions: {
        dossier_href: `/product-v2/#/tender/${encodeURIComponent(tenderId)}?section=dossier`,
        evidence_href: `/product-v2/#/tender/${encodeURIComponent(tenderId)}?section=documents`,
        graph_href: `/graph-v1/?tender_id=${encodeURIComponent(tenderId)}`,
      },
      flags: {
        weak_traceability: !traceability.best_snippet,
        incomplete_coverage: coverage !== "suficiente",
      },
    };
  }

  function buildFilterOptions(items) {
    const severities = [...new Set(items.map((item) => item.severity))].sort();
    const riskTypes = [...new Set(items.map((item) => item.primary_risk_type))].sort();
    const orgs = [...new Set(items.map((item) => item.org_name))].sort();
    const coverages = [...new Set(items.map((item) => item.coverage_status))].sort();
    return {
      severities,
      risk_types: riskTypes,
      orgs,
      coverages,
    };
  }

  function applyFilters(items, filters) {
    return items.filter((item) => {
      if (filters.severity && item.severity !== filters.severity) return false;
      if (filters.risk_type && item.primary_risk_type !== filters.risk_type) return false;
      if (filters.org_name && item.org_name !== filters.org_name) return false;
      if (filters.coverage_status && item.coverage_status !== filters.coverage_status) return false;
      if (filters.date_from && item.published_at && new Date(item.published_at) < new Date(filters.date_from)) return false;
      if (filters.date_to && item.published_at && new Date(item.published_at) > new Date(`${filters.date_to}T23:59:59Z`)) return false;
      return true;
    });
  }

  function adaptRiskRadarV2(raw, filters = {}) {
    const items = asArray(raw?.items)
      .map(adaptRiskItem)
      .sort((left, right) => right.risk_score - left.risk_score);
    const filteredItems = applyFilters(items, filters);

    return {
      fetched_at: nullableText(raw?.fetched_at),
      filters,
      filter_options: buildFilterOptions(items),
      items: filteredItems,
      totals: {
        all: items.length,
        filtered: filteredItems.length,
      },
      flags: {
        empty: filteredItems.length === 0,
      },
    };
  }

  window.RiskRadarV2Adapters = {
    adaptRiskRadarV2,
  };
})();
