/** A tiny toast system so every screen reports success and errors the same way. */
import { Alert, Snackbar } from "@mui/material";
import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

type Severity = "success" | "error" | "info";
interface ToastApi {
  show: (message: string, severity?: Severity) => void;
}

const ToastContext = createContext<ToastApi>({ show: () => undefined });

/** Access `show(message, severity)` from any component. */
export const useToast = () => useContext(ToastContext);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<{ message: string; severity: Severity } | null>(null);
  const show = useCallback((message: string, severity: Severity = "success") => setState({ message, severity }), []);
  const value = useMemo(() => ({ show }), [show]);
  return (
    <ToastContext.Provider value={value}>
      {children}
      <Snackbar
        open={!!state}
        autoHideDuration={5000}
        onClose={() => setState(null)}
        anchorOrigin={{ vertical: "top", horizontal: "center" }}
      >
        {state ? <Alert severity={state.severity} variant="filled" onClose={() => setState(null)}>{state.message}</Alert> : undefined}
      </Snackbar>
    </ToastContext.Provider>
  );
}
