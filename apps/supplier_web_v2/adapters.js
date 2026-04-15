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

  function daysSince(isoDate) {
    if (!isoDate) return null;
    const ts = new Date(isoDate).getTime();
    if (Number.isNaN(ts)) return null;
    const now = Date.now();
    return Math.max(0, Math.floor((now - ts) / (1000 * 60 * 60 * 24)));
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

  function activityBadge(lastActivityAt) {
    const days = daysSince(lastActivityAt);
    if (days === null) return { label: "Actividad no trazada", tone: "neutral", days_since: null };
    if (days <= 60) return { label: "Actividad reciente", tone: "ok", days_since: days };
    if (days <= 180) return { label: "Actividad moderada", tone: "watch", days_since: days };
    return { label: "Actividad antigua", tone: "risk", days_since: days };
  }

  function adaptHeader(raw) {
    const supplier = raw?.supplier || {};
    const compliance = raw?.compliance || {};
    const snapshot = raw?.commercial_snapshot || {};

    return {
      supplier_name: text(supplier.name, "Proveedor sin nombre"),
      tax_id: text(supplier.tax_id, "Sin RUT"),
      executive_summary: text(
        supplier.executive_summary,
        "Resumen ejecutivo no disponible con la evidencia cargada actualmente."
      ),
      activity: activityBadge(snapshot.last_activity_at),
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
      amount_uyu: item?.amount_uyu ?? null,
    }));
    const topCategories = asArray(snapshot.top_categories).map((item) => ({
      name: text(item?.name, "Categoría sin nombre"),
      count: Math.max(0, number(item?.count, 0)),
      amount_uyu: item?.amount_uyu ?? null,
    }));

    const awardsCount = Math.max(0, number(snapshot.awards_count, 0));
    const concentrationBuyer = topBuyers[0] || null;

    return {
      awards_count: awardsCount,
      historical_amount_uyu: snapshot.historical_amount_uyu ?? null,
      last_activity_at: nullableText(snapshot.last_activity_at),
      top_buyers: topBuyers,
      top_categories: topCategories,
      concentration: concentrationBuyer
        ? `${concentrationBuyer.name} lidera con ${concentrationBuyer.count} adjudicaciones.`
        : "Sin concentración identificable con la evidencia actual.",
      flags: {
        no_buyers: topBuyers.length === 0,
        no_categories: topCategories.length === 0,
        no_activity: !snapshot.last_activity_at,
        low_coverage: awardsCount === 0,
      },
    };
  }

  function adaptRelatedAwards(raw) {
    const awards = asArray(raw?.related_awards)
      .map((item) => ({
        tender_id: text(item?.tender_id, "sin-tender-id"),
        tender_title: text(item?.tender_title, "Adjudicación sin título"),
        buyer_name: nullableText(item?.buyer_name),
        amount_uyu: item?.amount_uyu ?? null,
        published_at: nullableText(item?.published_at),
      }))
      .sort((left, right) => new Date(right.published_at || 0) - new Date(left.published_at || 0));

    const recentAwardAt = awards[0]?.published_at || null;

    return {
      items: awards,
      recent_award_at: recentAwardAt,
      flags: {
        empty: awards.length === 0,
      },
    };
  }

  function adaptSignals(raw) {
    const signals = asArray(raw?.commercial_signals).map((item) => ({
      title: text(item?.title, "Señal"),
      detail: text(item?.detail, "Sin detalle"),
      tone: ["positive", "watch", "risk"].includes(item?.tone) ? item.tone : "watch",
    }));

    if (!signals.length) {
      return [{ title: "Sin señales fuertes", detail: "La evidencia comercial actual no permite inferencias robustas adicionales.", tone: "watch" }];
    }
    return signals;
  }

  function adaptRisks(raw) {
    const risks = asArray(raw?.risk_comments).map((item) => ({
      title: text(item?.title, "Riesgo"),
      detail: text(item?.detail, "Sin detalle"),
      level: ["bajo", "medio", "alto"].includes(String(item?.level || "").toLowerCase())
        ? String(item.level).toLowerCase()
        : "medio",
    }));

    if (!risks.length) {
      return [{ title: "Sin riesgos relevantes detectados", detail: "No se observan alertas críticas con la cobertura visible actual.", level: "bajo" }];
    }
    return risks;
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
      commercial_signals: adaptSignals(raw),
      risk_comments: adaptRisks(raw),
      action_links: adaptActionLinks(raw),
    };
  }

  window.SupplierV2Adapters = {
    adaptSupplierV2,
  };
})();
