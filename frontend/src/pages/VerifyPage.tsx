/** Public page: anyone can check a transcript, certificate or letter by its code (no sign-in). */
import CancelIcon from "@mui/icons-material/Cancel";
import VerifiedIcon from "@mui/icons-material/Verified";
import { Alert, Box, Button, Card, CardContent, Container, Stack, TextField, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import { API_URL } from "../api/api";
import type { VerifyResult } from "../api/types";
import { config } from "../lib/config";

type Outcome = { result: VerifyResult } | { error: string } | null;

/** Ask the API about ``code`` for the university named in the link (the QR code carries it). */
async function check(code: string, university: string): Promise<Outcome> {
  try {
    const resp = await fetch(`${API_URL}/verify/${encodeURIComponent(code)}/`, {
      // With one shared API address the link names the university; on its own domain no key is needed.
      headers: config.tenantMode === "key" ? { "X-University": university } : {},
    });
    const body = await resp.json();
    if (!resp.ok) return { error: body.detail ?? "This code could not be checked." };
    return { result: body as VerifyResult };
  } catch {
    return { error: "Cannot reach the server. It may be waking up; try again in a moment." };
  }
}

export default function VerifyPage() {
  const params = useParams();
  const [query] = useSearchParams();
  const university = query.get("u") ?? config.defaultUniversity;
  const [code, setCode] = useState(params.code ?? "");
  const [outcome, setOutcome] = useState<Outcome>(null);
  const [busy, setBusy] = useState(false);

  const run = async (value: string) => {
    if (!value.trim()) return;
    setBusy(true);
    setOutcome(await check(value.trim(), university));
    setBusy(false);
  };
  useEffect(() => { if (params.code) void run(params.code); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [params.code]);

  const r = outcome && "result" in outcome ? outcome.result : null;
  return (
    <Box sx={{ minHeight: "100vh", bgcolor: "background.default", py: 6 }}>
      <Container maxWidth="sm">
        <Typography variant="h4" component="h1" sx={{ mb: 0.5 }}>Verify a document</Typography>
        <Typography color="text.secondary" sx={{ mb: 2 }}>Enter the code printed under the QR code to confirm a transcript, certificate or letter is genuine.</Typography>
        <Box sx={{ width: 48, height: 3, bgcolor: "secondary.main", mb: 3, borderRadius: 2 }} />
        <Stack direction={{ xs: "column", sm: "row" }} spacing={1.5} sx={{ mb: 3 }}>
          <TextField label="Document code" placeholder="XXXX-XXXX-XXXX" value={code} onChange={(e) => setCode(e.target.value)} onKeyDown={(e) => e.key === "Enter" && run(code)} />
          <Button variant="contained" disabled={busy} onClick={() => run(code)} sx={{ minWidth: 120 }}>Check</Button>
        </Stack>
        {outcome && "error" in outcome && <Alert severity="warning">{outcome.error}</Alert>}
        {r && (
          <Card><CardContent>
            <Stack direction="row" spacing={1.5} alignItems="center" sx={{ mb: 2 }}>
              {r.valid ? <VerifiedIcon color="success" fontSize="large" /> : <CancelIcon color="error" fontSize="large" />}
              <Typography variant="h5">{r.valid ? "This document is genuine" : "This document is no longer valid"}</Typography>
            </Stack>
            {!r.valid && <Alert severity="error" sx={{ mb: 2 }}>Withdrawn by the university: {r.revoked_reason}</Alert>}
            <Typography><b>{r.kind}</b> · {r.code}</Typography>
            <Typography>Issued to <b>{r.name}</b></Typography>
            <Typography>{r.programme}</Typography>
            {r.classification && <Typography>Classification: <b>{r.classification}</b></Typography>}
            {r.cgpa && <Typography>CGPA: <b>{r.cgpa}</b>{r.interim ? " (results to date; the student is still studying)" : ""}</Typography>}
            <Typography color="text.secondary" sx={{ mt: 1 }}>Issued on {r.issued_on}</Typography>
          </CardContent></Card>
        )}
        <Typography variant="caption" color="text.secondary" component="p" sx={{ mt: 4 }}>
          Only the facts needed to check a document are shown. Final-year project · Kalibbala Joseph · Nexus International University
        </Typography>
      </Container>
    </Box>
  );
}
