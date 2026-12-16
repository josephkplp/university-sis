/// <reference types="vite/client" />
interface ImportMetaEnv {
  readonly VITE_API_URL?: string;
  readonly VITE_TENANT_MODE?: string;
  readonly VITE_DEFAULT_UNIVERSITY?: string;
  readonly VITE_GOOGLE_CLIENT_ID?: string;
  readonly VITE_PAYMENTS_SANDBOX?: string;
}
