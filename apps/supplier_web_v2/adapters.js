(function initSupplierV2Adapters() {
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

  function toComplianceStatus(rawStatus) {
    if (!rawStatus) return { label: "Sin evidencia", tone: "neutral" };
    const normalized = String(rawStatus).toLowerCase();
    if (["vigente", "al_dia", "ok", "active"].includes(normalized)) {
      return { label: text(rawStatus), tone: "ok" };
    }
    if (["vencido", "observado", "pendiente", "blocked"].includes(normalized)) {
      return { label: text(rawStatus), tone: "risk" };
    }
    return { label: text(rawStatus), tone: "neutral" };
  }

  function adaptHeader(raw) {
    const supplier = raw?.supplier || {};
    const compliance = raw?.compliance || {};
    return {
      supplier_name: text(supplier.name, "Proveedor sin nombre"),
      tax_id: text(supplier.tax_id, "Sin RUT"),
      executive_summary: text(
        supplier.executive_summary,
        "Resumen ejecutivo no disponible con la evidencia cargada actualmente."
      ),
      rupe: {
        ...toComplianceStatus(compliance.rupe_status),
        checked_at: nullableText(compliance.rupe_checked_at),
      },
      dgi: {
        ...toComplianceStatus(compliance.dgi_status),
        checked_at: nullableText(compliance.dgi_checked_at),
      },
    };
  }

  function adaptSnapshot(raw) {
    const snapshot = raw?.commercial_snapshot || {};
    const topBuyers = asArray(snapshot.top_buyers).map((item) => ({
      name: text(item?.name, "Comprador sin nombre"),
      count: Math.max(0, number(item?.count, 0)),
    }));
    const topCategories = asArray(snapshot.top_categories).map((item) => ({
      name: text(item?.name, "Categoría sin nombre"),
      count: Math.max(0, number(item?.count, 0)),
    }));

    return {
      awards_count: Math.max(0, number(snapshot.awards_count, 0)),
      historical_amount_uyu: snapshot.historical_amount_uyu ?? null,
      last_activity_at: nullableText(snapshot.last_activity_at),
      top_buyers: topBuyers,
      top_categories: topCategories,
      flags: {
        no_buyers: topBuyers.length === 0,
        no_categories: topCategories.length === 0,
        no_activity: !snapshot.last_activity_at,
      },
    };
  }

  function adaptRelatedAwards(raw) {
    const awards = asArray(raw?.related_awards).map((item) => ({
      tender_id: text(item?.tender_id, "sin-tender-id"),
      tender_title: text(item?.tender_title, "Adjudicación sin título"),
      buyer_name: nullableText(item?.buyer_name),
      amount_uyu: item?.amount_uyu ?? null,
      published_at: nullableText(item?.published_at),
    }));
    return {
      items: awards,
      flags: {
        empty: awards.length === 0,
      },
    };
  }

  function adaptActionLinks(raw) {
    const taxId = encodeURIComponent(raw?.supplier?.tax_id || "");
    return {
      graph_v1_href: `/graph-v1/?supplier_rut=${taxId}`,
      product_v2_href: `/product-v2/#/tenders?q=${taxId}`,
      notes: [
        "Wiring conceptual listo para desktop; integración real pendiente en surfaces existentes.",
      ],
    };
  }

  function adaptSupplierV2(raw) {
    return {
      header: adaptHeader(raw),
      snapshot: adaptSnapshot(raw),
      related_awards: adaptRelatedAwards(raw),
      action_links: adaptActionLinks(raw),
    };
  }

  window.SupplierV2Adapters = {
    adaptSupplierV2,
  };
})();
