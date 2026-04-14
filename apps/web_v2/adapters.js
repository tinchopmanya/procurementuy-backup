(function initWebV2Adapters() {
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

  function adaptTenderListItem(raw) {
    return {
      id: text(raw?.id, "sin-id"),
      external_id: text(raw?.external_id, "sin-external-id"),
      title: text(raw?.title, "Tender sin título"),
      procurement_method: nullableText(raw?.procurement_method),
      organization_name: nullableText(raw?.organization_name),
      status: text(raw?.status, "unknown"),
      published_at: nullableText(raw?.published_at),
      closing_at: nullableText(raw?.closing_at),
      flags: {
        incomplete: !raw?.organization_name || !raw?.procurement_method || !raw?.closing_at,
      },
    };
  }

  function adaptDocument(raw) {
    return {
      file_name: text(raw?.file_name, "documento-sin-nombre"),
      file_extension: nullableText(raw?.file_extension),
      file_size_bytes: Number(raw?.file_size_bytes || 0),
      source_domain: nullableText(raw?.source_domain),
      document_type: text(raw?.document_type, "attachment"),
      mime_type: nullableText(raw?.mime_type),
      downloaded_at: nullableText(raw?.downloaded_at),
      text_extraction_status: nullableText(raw?.text_extraction_status),
      source_url: text(raw?.source_url, ""),
      download_url: nullableText(raw?.download_url),
    };
  }

  function adaptFact(raw) {
    return {
      fact_name: text(raw?.fact_name, "fact"),
      fact_value: nullableText(raw?.fact_value),
      fact_value_text: nullableText(raw?.fact_value_text),
      page_from: Number(raw?.page_from || 0),
      source_snippet: nullableText(raw?.source_snippet),
      confidence: Number(raw?.confidence || 0),
      unit: nullableText(raw?.unit),
      fact_value_num: raw?.fact_value_num ?? null,
    };
  }

  function adaptTenderDetail(raw) {
    return {
      documents: asArray(raw?.documents).map(adaptDocument),
      facts: asArray(raw?.facts).map(adaptFact),
    };
  }

  window.WebV2Adapters = {
    adaptTenderListItem,
    adaptTenderDetail,
  };
})();

