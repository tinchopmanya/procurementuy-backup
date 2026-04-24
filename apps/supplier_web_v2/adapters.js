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

  function normalizeRut(value) {
    return String(value ?? "").replaceAll(/\D/g, "");
  }

  function daysSince(isoDate) {
    if (!isoDate) return null;
    const ts = new Date(isoDate).getTime();
    if (Number.isNaN(ts)) return null;
    return Math.max(0, Math.floor((Date.now() - ts) / (1000 * 60 * 60 * 24)));
  }

  function activityBadge(lastActivityAt) {
    const days = daysSince(lastActivityAt);
    if (days === null) return { label: "Actividad no trazada", tone: "neutral", days_since: null };
    if (days <= 60) return { label: "Actividad reciente", tone: "ok", days_since: days };
    if (days <= 180) return { label: "Actividad moderada", tone: "watch", days_since: days };
    return { label: "Actividad antigua", tone: "risk", days_since: days };
  }

  function registrationTone(status, note) {
    const normalized = String(status || "").toLowerCase();
    const noteText = String(note || "").toLowerCase();
    if (["valid", "vigente", "active", "ok", "al_dia", "al dia"].includes(normalized)) return "ok";
    if (!status || normalized === "not_available") return "watch";
    if (
      ["official_service_fault", "integration_blocked_signature_required", "lookup_failed", "response_unclassified"].includes(normalized)
      || noteText.includes("degrad")
      || noteText.includes("no utilizable")
    ) {
      return "watch";
    }
    return "risk";
  }

  function adaptHeader(raw) {
    const registrations = raw?.registrations || {};
    const rupe = registrations.rupe || {};
    const dgi = registrations.dgi || {};

    return {
      supplier_name: text(raw?.name, "Proveedor sin nombre visible"),
      tax_id: text(raw?.rut, "Sin RUT"),
      activity: activityBadge(raw?.last_activity_at),
      rupe: {
        label: text(rupe.status, "Sin evidencia"),
        checked_at: nullableText(rupe.checked_at),
        note: nullableText(rupe.note),
        tone: registrationTone(rupe.status, rupe.note),
      },
      dgi: {
        label: text(dgi.status, "Sin evidencia"),
        checked_at: nullableText(dgi.checked_at),
        note: nullableText(dgi.note),
        tone: registrationTone(dgi.status, dgi.note),
      },
    };
  }

  function adaptSnapshot(raw) {
    const topOrgs = asArray(raw?.top_orgs).map((item) => ({
      name: text(item?.org_name, "Organismo sin dato"),
      count: Math.max(0, number(item?.count, 0)),
    }));
    const awardsCount = Math.max(0, number(raw?.awards_count, 0));
    const coverage = text(raw?.evidence_summary?.coverage, "limited").toLowerCase();

    return {
      awards_count: awardsCount,
      historical_amount_uyu: raw?.historical_amount_uyu ?? null,
      last_activity_at: nullableText(raw?.last_activity_at),
      top_buyers: topOrgs,
      coverage,
      concentration: topOrgs[0]
        ? `${topOrgs[0].name} lidera con ${topOrgs[0].count} adjudicaciones visibles.`
        : "Sin organismos recurrentes visibles en la cobertura actual.",
      flags: {
        no_buyers: topOrgs.length === 0,
        no_activity: !raw?.last_activity_at,
        low_coverage: awardsCount === 0 || coverage === "limited",
      },
    };
  }

  function adaptRelatedAwards(raw) {
    const items = asArray(raw?.recent_awards)
      .map((item) => ({
        tender_id: text(item?.tender_id, "sin-tender-id"),
        tender_title: text(item?.tender_title, "Adjudicacion sin titulo"),
        buyer_name: nullableText(item?.org_name),
        amount_uyu: item?.amount_uyu ?? null,
        amount_reference: item?.amount_reference ?? null,
        amount_currency: nullableText(item?.amount_currency),
        published_at: nullableText(item?.published_at),
        source_url: nullableText(item?.source_url),
      }))
      .sort((left, right) => new Date(right.published_at || 0) - new Date(left.published_at || 0));

    return {
      items,
      recent_award_at: items[0]?.published_at || null,
      flags: {
        empty: items.length === 0,
      },
    };
  }

  function adaptCoverage(raw) {
    const evidence = raw?.evidence_summary || {};
    const coverage = text(evidence.coverage, "limited").toLowerCase();
    const notes = asArray(evidence.notes).map((item) => text(item));
    const sources = asArray(evidence.sources).map((item) => text(item));
    return {
      coverage,
      notes,
      sources,
      tone: coverage === "high" ? "ok" : coverage === "medium" ? "watch" : "risk",
    };
  }

  function adaptActionLinks(raw) {
    const rut = encodeURIComponent(normalizeRut(raw?.rut));
    const currentUrl = new URL(window.location.href);
    const returnTo = currentUrl.searchParams.get("return_to");
    const selfParams = new URLSearchParams({ rut, mode: "live" });
    if (returnTo) selfParams.set("return_to", returnTo);

    return {
      graph_v1_href: `/graph-v1/?supplier_rut=${rut}`,
      self_href: `/supplier-v2/?${selfParams.toString()}`,
      notes: [
        "Esta vista usa el contrato real de producto y degrada la cobertura no disponible con honestidad.",
      ],
    };
  }

  function adaptSupplierV2(raw) {
    return {
      header: adaptHeader(raw),
      snapshot: adaptSnapshot(raw),
      related_awards: adaptRelatedAwards(raw),
      coverage: adaptCoverage(raw),
      action_links: adaptActionLinks(raw),
    };
  }

  window.SupplierV2Adapters = {
    adaptSupplierV2,
  };
})();
