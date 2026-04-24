(function initPliegoClaroSession() {
  const STORAGE_KEY = "pliegoclaro.shell.session.v1";
  const DEFAULT_SESSION = {
    workspace_slug: "local-dev",
    workspace_name: "Local Dev",
    auth_provider: "dev_local",
    auth_subject: "local-dev-user",
    auth_display_name: "Equipo piloto",
    auth_email: "piloto@pliegoclaro.local",
  };

  function compact(value) {
    return String(value ?? "").trim();
  }

  function humanizeSlug(slug) {
    const normalized = compact(slug).replaceAll(/[-_]+/g, " ");
    if (!normalized) return DEFAULT_SESSION.workspace_name;
    return normalized.replace(/\b\w/g, (match) => match.toUpperCase());
  }

  function normalizeSession(raw) {
    const workspaceSlug = compact(raw?.workspace_slug) || DEFAULT_SESSION.workspace_slug;
    const authProvider = compact(raw?.auth_provider) || DEFAULT_SESSION.auth_provider;
    const authSubject = compact(raw?.auth_subject) || DEFAULT_SESSION.auth_subject;
    const authDisplayName = compact(raw?.auth_display_name) || authSubject || DEFAULT_SESSION.auth_display_name;
    const authEmail = compact(raw?.auth_email) || DEFAULT_SESSION.auth_email;
    return {
      workspace_slug: workspaceSlug,
      workspace_name: compact(raw?.workspace_name) || humanizeSlug(workspaceSlug),
      auth_provider: authProvider,
      auth_subject: authSubject,
      auth_display_name: authDisplayName,
      auth_email: authEmail,
    };
  }

  function readSession() {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) return null;
      return normalizeSession(JSON.parse(raw));
    } catch (_error) {
      return null;
    }
  }

  function resolveSession() {
    return normalizeSession(readSession() || DEFAULT_SESSION);
  }

  function writeSession(input) {
    const normalized = normalizeSession(input || {});
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(normalized));
    return normalized;
  }

  function clearSession() {
    window.localStorage.removeItem(STORAGE_KEY);
  }

  function hasStoredSession() {
    return Boolean(readSession());
  }

  function buildHeaders() {
    const session = resolveSession();
    return {
      "X-Workspace-Slug": session.workspace_slug,
      "X-Auth-Provider": session.auth_provider,
      "X-Auth-Subject": session.auth_subject,
      "X-Auth-Email": session.auth_email,
      "X-Auth-Display-Name": session.auth_display_name,
    };
  }

  function describeSession() {
    const session = resolveSession();
    return `${session.workspace_name} · ${session.auth_display_name || session.auth_subject} · ${session.auth_provider}`;
  }

  window.PliegoClaroSession = {
    readSession,
    resolveSession,
    writeSession,
    clearSession,
    hasStoredSession,
    buildHeaders,
    describeSession,
  };
})();
