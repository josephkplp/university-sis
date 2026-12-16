import { describe, expect, it } from "vitest";
import { resolveConfig } from "./config";

describe("runtime configuration", () => {
  it("falls back to shared-address mode and the local API when nothing is configured", () => {
    const c = resolveConfig({});
    expect(c.tenantMode).toBe("key");
    expect(c.apiUrl.endsWith("/")).toBe(false);
  });
  it("uses the values the container wrote into config.js", () => {
    const c = resolveConfig({ apiUrl: "/api/", tenantMode: "domain", paymentsSandbox: "1", defaultUniversity: "niu" });
    expect(c).toMatchObject({ apiUrl: "/api", tenantMode: "domain", paymentsSandbox: true, defaultUniversity: "niu" });
  });
  it("ignores empty runtime values", () => {
    expect(resolveConfig({ tenantMode: "", apiUrl: "" }).tenantMode).toBe("key");
  });
});
