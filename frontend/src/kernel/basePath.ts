// TRACE: M0-FN-05 -> docs/modules/M0-kernel-studio/functional.md
// 运行时子路径前缀自适应工具（本地 `/` 与 129 生产 `/aihr/` 同一套源码构建复用）

function detectBasePrefix(): string {
  const pathname = typeof window !== "undefined" ? window.location.pathname : "";
  if (pathname === "/aihr" || pathname.startsWith("/aihr/")) {
    return "/aihr";
  }
  return "";
}

export const BASE_PREFIX = detectBasePrefix();

export function withBase(path: string): string {
  if (!path.startsWith("/") || !BASE_PREFIX) return path;
  if (path === BASE_PREFIX || path.startsWith(`${BASE_PREFIX}/`)) return path;
  return `${BASE_PREFIX}${path}`;
}

export function stripBase(pathname: string): string {
  if (!BASE_PREFIX) return pathname || "/";
  if (pathname === BASE_PREFIX) return "/";
  if (pathname.startsWith(`${BASE_PREFIX}/`)) {
    const rest = pathname.slice(BASE_PREFIX.length);
    return rest || "/";
  }
  return pathname || "/";
}

let fetchWrapped = false;

export function installBasePathFetchInterceptor(): void {
  if (fetchWrapped || typeof window === "undefined" || !BASE_PREFIX) return;
  fetchWrapped = true;
  const origFetch = window.fetch.bind(window);
  window.fetch = (input: RequestInfo | URL, init?: RequestInit) => {
    if (typeof input === "string" && input.startsWith("/api/")) {
      return origFetch(withBase(input), init);
    }
    return origFetch(input, init);
  };
}

export function formatApiError(body: unknown, fallback: string): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail?: unknown }).detail;
    if (typeof detail === "string" && detail.trim()) {
      return detail.trim();
    }
    if (Array.isArray(detail)) {
      const msgs = detail
        .map((item) => {
          if (typeof item === "string") return item.trim();
          if (item && typeof item === "object" && "msg" in item) {
            return String((item as { msg?: unknown }).msg || "").replace(/^Value error,\s*/i, "").trim();
          }
          return "";
        })
        .filter(Boolean);
      if (msgs.length > 0) {
        return msgs.join("；");
      }
    }
  }
  return fallback;
}
