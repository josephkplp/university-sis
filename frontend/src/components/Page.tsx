/** Shared page chrome: title block, loading and empty states. */
import { Alert, Box, CircularProgress, Stack, Typography } from "@mui/material";
import type { ReactNode } from "react";
import { errorText } from "../api/api";

export function Page({ title, subtitle, actions, children }: {
  title: string; subtitle?: string; actions?: ReactNode; children: ReactNode;
}) {
  return (
    <Box>
      <Stack direction={{ xs: "column", sm: "row" }} justifyContent="space-between" spacing={1.5} sx={{ mb: 3 }}>
        <Box>
          <Typography variant="h4" component="h1">{title}</Typography>
          {subtitle && <Typography color="text.secondary" sx={{ mt: 0.5 }}>{subtitle}</Typography>}
          <Box sx={{ width: 48, height: 3, bgcolor: "secondary.main", mt: 1.5, borderRadius: 2 }} />
        </Box>
        {actions && <Stack direction="row" spacing={1} alignItems="flex-start">{actions}</Stack>}
      </Stack>
      {children}
    </Box>
  );
}

/** Shows a spinner while loading, the error if any, otherwise the children. */
export function Async({ loading, error, children }: { loading: boolean; error?: unknown; children: ReactNode }) {
  if (loading) return <Box sx={{ py: 6, textAlign: "center" }}><CircularProgress size={28} /></Box>;
  if (error) return <Alert severity="error">{errorText(error)}</Alert>;
  return <>{children}</>;
}

export function Empty({ text }: { text: string }) {
  return (
    <Box sx={{ py: 5, textAlign: "center", color: "text.secondary", border: "1px dashed", borderColor: "divider", borderRadius: 2 }}>
      {text}
    </Box>
  );
}
