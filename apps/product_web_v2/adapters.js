(function initProductV2Adapters() {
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

  function adaptDecisionSummary(raw) {
    return {
      recommendation: text(raw?.recommendation, "Revisar"),
      summary: text(raw?.summary, "No hay resumen ejecutivo disponible."),
      confidence_label: text(raw?.confidence_label, "Media"),
    };
  }

  function adaptCoverageSummary(raw) {
    return {
      documents_total: Math.max(0, number(raw?.documents_total, 0)),
      documents_parsed: Math.max(0, number(raw?.documents_parsed, 0)),
      documents_pending: Math.max(0, number(raw?.documents_pending, 0)),
      extraction_completeness: text(raw?.extraction_completeness, "unknown"),
      evidence_strength: text(raw?.evidence_strength, "low"),
      important_gaps: asArray(raw?.important_gaps).map((item) => text(item, "")).filter(Boolean),
    };
  }

  function adaptSupplierSnapshot(raw) {
    if (!raw) return null;
    return {
      coverage: text(raw?.coverage, "limited"),
      awards_count: Math.max(0, number(raw?.awards_count, 0)),
      recent_awards_count: Math.max(0, number(raw?.recent_awards_count, 0)),
      top_orgs: asArray(raw?.top_orgs).map((item) => text(item, "")).filter(Boolean),
      historical_amount_uyu: raw?.historical_amount_uyu ?? null,
      last_activity_at: nullableText(raw?.last_activity_at),
    };
  }

  function adaptNextStep(raw) {
    return {
      label: text(raw?.label, "Accion"),
      href: text(raw?.href, "#"),
      kind: text(raw?.kind, "link"),
    };
  }

  function adaptTenderListItem(raw) {
    const orgName = nullableText(raw?.org_name);
    const procurementType = nullableText(raw?.procurement_type);
    const deadline = nullableText(raw?.deadline);
    return {
      id: text(raw?.id, "sin-id"),
      title: text(raw?.title, "Tender sin título"),
      org_name: orgName,
      procurement_type: procurementType,
      status: text(raw?.status, "unknown"),
      deadline,
      docs_count: number(raw?.docs_count, 0),
      published_at: nullableText(raw?.published_at),
      score_bucket: nullableText(raw?.score_bucket),
      flags: {
        incomplete: !orgName || !procurementType || !deadline,
      },
    };
  }

  function adaptDocumentItem(raw) {
    return {
      id: text(raw?.id, "sin-document-id"),
      title: nullableText(raw?.title),
      filename: text(raw?.filename, "documento-sin-nombre"),
      document_type: text(raw?.document_type, "attachment"),
      pages: Math.max(0, number(raw?.pages, 0)),
      parsed: Boolean(raw?.parsed),
    };
  }

  function adaptKeyDocumentItem(raw) {
    return {
      id: text(raw?.id, "sin-document-id"),
      title: text(raw?.title, "Documento sin titulo"),
      document_type: nullableText(raw?.document_type),
      pages: Math.max(0, number(raw?.pages, 0)),
      parsed: Boolean(raw?.parsed),
      priority_reason: text(raw?.priority_reason, "Priorizacion sin detalle disponible."),
      priority_confidence: text(raw?.priority_confidence, "baja"),
      signals: asArray(raw?.signals).map((item) => text(item, "")).filter(Boolean),
      evidence_count: Math.max(0, number(raw?.evidence_count, 0)),
      segment_count: Math.max(0, number(raw?.segment_count, 0)),
      snippet_available: Boolean(raw?.snippet_available),
      best_evidence: raw?.best_evidence
        ? {
            snippet: nullableText(raw?.best_evidence?.snippet),
            evidence_type: nullableText(raw?.best_evidence?.evidence_type),
            page_from: raw?.best_evidence?.page_from ?? null,
            page_to: raw?.best_evidence?.page_to ?? null,
            confidence: raw?.best_evidence?.confidence ?? null,
            section_label: nullableText(raw?.best_evidence?.section_label),
            segment_source: nullableText(raw?.best_evidence?.segment_source),
            insufficient_reason: nullableText(raw?.best_evidence?.insufficient_reason),
          }
        : null,
    };
  }

  function adaptKeyFactItem(raw) {
    return {
      title: text(raw?.title, "Hallazgo sin titulo"),
      fact_type: nullableText(raw?.fact_type),
      signal_label: text(raw?.signal_label, "Señal exploratoria"),
      confidence: raw?.confidence ?? null,
      snippet: text(raw?.snippet, "Sin snippet"),
      document_id: text(raw?.document_id, "sin-document-id"),
      document_title: text(raw?.document_title, "Documento sin titulo"),
      page_from: raw?.page_from ?? null,
      page_to: raw?.page_to ?? null,
      section_label: nullableText(raw?.section_label),
      segment_source: nullableText(raw?.segment_source),
      action_ref: nullableText(raw?.action_ref),
    };
  }

  function adaptEvidenceItem(raw) {
    return {
      snippet: text(raw?.snippet, "Sin snippet"),
      page_from: number(raw?.page_from ?? raw?.page, 0),
      page_to: number(raw?.page_to ?? raw?.page_from ?? raw?.page, number(raw?.page_from ?? raw?.page, 0)),
      confidence: number(raw?.confidence, 0),
      evidence_rank: raw?.evidence_rank ?? null,
      retrieval_score: raw?.retrieval_score ?? null,
      section_label: nullableText(raw?.section_label),
      evidence_type: nullableText(raw?.evidence_type),
      segment_type: nullableText(raw?.segment_type),
      segment_source: nullableText(raw?.segment_source),
      segment_id: nullableText(raw?.segment_id),
      match_signals: asArray(raw?.match_signals),
    };
  }

  function deriveDetailFlags(detail) {
    const documents = detail.documents;
    const parsedCount = documents.filter((item) => item.parsed).length;
    return {
      no_documents: documents.length === 0,
      partial_extraction: parsedCount > 0 && parsedCount < documents.length,
      incomplete: !detail.org_name || !detail.procurement_type || !detail.deadline,
    };
  }

  function adaptTenderDetail(raw) {
    const detail = {
      id: text(raw?.id, "sin-id"),
      title: text(raw?.title, "Tender sin título"),
      org_name: nullableText(raw?.org_name),
      procurement_type: nullableText(raw?.procurement_type),
      status: text(raw?.status, "unknown"),
      published_at: nullableText(raw?.published_at),
      deadline: nullableText(raw?.deadline),
      score: raw?.score || null,
      source_url: nullableText(raw?.source_url),
      supplier_summary: raw?.supplier_summary || null,
      decision_summary: adaptDecisionSummary(raw?.decision_summary),
      coverage_summary: adaptCoverageSummary(raw?.coverage_summary),
      supplier_snapshot: adaptSupplierSnapshot(raw?.supplier_snapshot),
      key_facts: asArray(raw?.key_facts).map(adaptKeyFactItem),
      key_documents: asArray(raw?.key_documents).map(adaptKeyDocumentItem),
      next_steps: asArray(raw?.next_steps).map(adaptNextStep),
      documents: asArray(raw?.documents).map(adaptDocumentItem),
      items: asArray(raw?.items).map((item) => ({
        description: text(item?.description, "Item sin descripción"),
        quantity: item?.quantity ?? null,
        unit: nullableText(item?.unit),
        catalog_code: nullableText(item?.catalog_code),
      })),
    };
    detail.flags = deriveDetailFlags(detail);
    return detail;
  }

  function adaptTenderListResponse(raw) {
    const items = asArray(raw?.items).map(adaptTenderListItem);
    return {
      items,
      total: number(raw?.total, items.length),
      page: Math.max(1, number(raw?.page, 1)),
      per_page: Math.max(1, number(raw?.per_page, 12)),
      flags: { empty: items.length === 0 },
    };
  }

  function adaptSummaryPayload(raw) {
    return {
      summary: text(raw?.summary, "Sin resumen"),
      insufficient_evidence_reason: nullableText(raw?.insufficient_evidence_reason),
      key_facts: asArray(raw?.key_facts).map((fact) => ({
        fact: text(fact?.fact, "fact"),
        snippet: text(fact?.snippet, "Sin snippet"),
        confidence: number(fact?.confidence, 0),
        page_from: fact?.page_from ?? null,
        page_to: fact?.page_to ?? null,
        evidence_rank: fact?.evidence_rank ?? null,
        retrieval_score: fact?.retrieval_score ?? null,
        section_label: nullableText(fact?.section_label),
        evidence_type: nullableText(fact?.evidence_type),
        segment_type: nullableText(fact?.segment_type),
        segment_source: nullableText(fact?.segment_source),
        segment_id: nullableText(fact?.segment_id),
        match_signals: asArray(fact?.match_signals),
      })),
    };
  }

  function adaptAnswerPayload(raw) {
    return {
      answer: text(raw?.answer, "Sin respuesta"),
      insufficient_evidence_reason: nullableText(raw?.insufficient_evidence_reason),
      evidence: asArray(raw?.evidence).map(adaptEvidenceItem),
      flags: {
        no_evidence: asArray(raw?.evidence).length === 0,
      },
    };
  }

  function adaptFilters(raw) {
    const defaults = {
      page: 1,
      per_page: 12,
      sort_by: "score_bucket",
      org_id: "",
      procurement_type: "",
      status: "",
      date_from: "",
      date_to: "",
      q: "",
      selected_tender_id: "",
    };
    return { ...defaults, ...(raw || {}) };
  }

  function adaptIntelligenceOverview(raw) {
    return {
      meta: raw?.meta || null,
      opportunity_overview: {
        confidence: text(raw?.opportunity_overview?.confidence, "insufficient"),
        summary: text(raw?.opportunity_overview?.summary, "Todavia no hay suficiente senal para construir una lectura integrada."),
        notes: asArray(raw?.opportunity_overview?.notes).map((item) => text(item, "")).filter(Boolean),
      },
      pricing_intelligence: {
        confidence: text(raw?.pricing_intelligence?.confidence, "insufficient"),
        reference_range_min: raw?.pricing_intelligence?.reference_range_min ?? null,
        reference_range_median: raw?.pricing_intelligence?.reference_range_median ?? null,
        reference_range_max: raw?.pricing_intelligence?.reference_range_max ?? null,
        currency: text(raw?.pricing_intelligence?.currency, "UYU"),
        sample_size: Math.max(0, number(raw?.pricing_intelligence?.sample_size, 0)),
        notes: asArray(raw?.pricing_intelligence?.notes).map((item) => text(item, "")).filter(Boolean),
      },
      award_price_benchmark: {
        coverage: text(raw?.award_price_benchmark?.coverage, "insufficient"),
        sample_size: Math.max(0, number(raw?.award_price_benchmark?.sample_size, 0)),
        median_price: raw?.award_price_benchmark?.median_price ?? null,
        currency: text(raw?.award_price_benchmark?.currency, "UYU"),
        notes: asArray(raw?.award_price_benchmark?.notes).map((item) => text(item, "")).filter(Boolean),
      },
      risk_radar: {
        coverage: text(raw?.risk_radar?.coverage, "insufficient"),
        level: text(raw?.risk_radar?.level, "insufficient"),
        key_signals: asArray(raw?.risk_radar?.key_signals).map((item) => text(item, "")).filter(Boolean),
        notes: asArray(raw?.risk_radar?.notes).map((item) => text(item, "")).filter(Boolean),
      },
      competitor_concentration: {
        coverage: text(raw?.competitor_concentration?.coverage, "insufficient"),
        level: text(raw?.competitor_concentration?.level, "insufficient"),
        top_1_share: number(raw?.competitor_concentration?.top_1_share, 0),
        top_3_share: number(raw?.competitor_concentration?.top_3_share, 0),
        supplier_count: Math.max(0, number(raw?.competitor_concentration?.supplier_count, 0)),
        notes: asArray(raw?.competitor_concentration?.notes).map((item) => text(item, "")).filter(Boolean),
      },
      import_cost_proxy: {
        coverage: text(raw?.import_cost_proxy?.coverage, "insufficient"),
        confidence: text(raw?.import_cost_proxy?.confidence, "insufficient"),
        reference_min: raw?.import_cost_proxy?.reference_min ?? null,
        reference_median: raw?.import_cost_proxy?.reference_median ?? null,
        reference_max: raw?.import_cost_proxy?.reference_max ?? null,
        currency: text(raw?.import_cost_proxy?.currency, "USD"),
        sample_size: Math.max(0, number(raw?.import_cost_proxy?.sample_size, 0)),
        notes: asArray(raw?.import_cost_proxy?.notes).map((item) => text(item, "")).filter(Boolean),
      },
      coverage: {
        coverage: text(raw?.coverage?.coverage, "insufficient"),
        sources_available: asArray(raw?.coverage?.sources_available).map((item) => text(item, "")).filter(Boolean),
        sources_missing: asArray(raw?.coverage?.sources_missing).map((item) => text(item, "")).filter(Boolean),
        notes: asArray(raw?.coverage?.notes).map((item) => text(item, "")).filter(Boolean),
      },
      warnings: asArray(raw?.warnings).map((item) => text(item, "")).filter(Boolean),
      disclaimers: asArray(raw?.disclaimers).map((item) => text(item, "")).filter(Boolean),
      actions: raw?.actions || {},
      deep_links: raw?.deep_links || {},
    };
  }

  window.ProductV2Adapters = {
    adaptIntelligenceOverview,
    adaptFilters,
    adaptTenderListItem,
    adaptTenderListResponse,
    adaptTenderDetail,
    adaptDocumentItem,
    adaptEvidenceItem,
    adaptSummaryPayload,
    adaptAnswerPayload,
  };
})();

