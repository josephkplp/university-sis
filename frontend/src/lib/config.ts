/**
 * Runtime configuration.
 *
 * Values come first from `config.js` (written by the Docker image at start-up from
 * environment variables), then from the VITE_* variables the app was built with,
 * then from defaults. One build therefore serves any university and either mode.
 *
 * tenantMode:
 *  - "domain": the university is chosen by the web address (sis.niu.ac.ug). The
 *    sign-in screen asks no university key and no X-University header is sent.
 *  - "key": one shared API address; the person types their university key, sent
 *    as the X-University header (free demo hosting, local development).
 */
export interface RuntimeConfig {
  apiUrl: string;
  tenantMode: "domain" | "key";
  defaultUniversity: string;
  googleClientId: string;
  paymentsSandbox: boolean;
}

export type RawConfig = Partial<Record<keyof RuntimeConfig, string | boolean>>;

/** The values `config.js` put on `window`, if any. */
function fromWindow(): RawConfig {
  return (typeof window !== "undefined" && (window as unknown as { __SIS_CONFIG__?: RawConfig }).__SIS_CONFIG__) || {};
}

/** Build the configuration from runtime values, build-time values and defaults. */
export function resolveConfig(runtime: RawConfig = fromWindow()): RuntimeConfig {
  const env = import.meta.env;
  const pick = (key: keyof RuntimeConfig, built: string | undefined, fallback: string) => {
    const value = runtime[key];
    return value !== undefined && value !== "" ? String(value) : built || fallback;
  };
  const mode = pick("tenantMode", env.VITE_TENANT_MODE, "key");
  return {
    apiUrl: pick("apiUrl", env.VITE_API_URL, "http://localhost:8000/api").replace(/\/$/, ""),
    tenantMode: mode === "domain" ? "domain" : "key",
    defaultUniversity: pick("defaultUniversity", env.VITE_DEFAULT_UNIVERSITY, "demo"),
    googleClientId: pick("googleClientId", env.VITE_GOOGLE_CLIENT_ID, ""),
    paymentsSandbox: ["1", "true"].includes(pick("paymentsSandbox", env.VITE_PAYMENTS_SANDBOX, "0")),
  };
}

export const config = resolveConfig();
