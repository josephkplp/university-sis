/** Finance: bank and mobile-money partners that confirm PRN payments automatically. */
import { Alert, Box, Button, Card, CardContent, Chip, MenuItem, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { API_URL, errorText, useAddChannelMutation, useChannelsQuery, useRevokeChannelMutation } from "../api/api";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { when } from "../lib/format";

export default function ChannelsPage() {
  const toast = useToast();
  const { data, isLoading, error } = useChannelsQuery();
  const [add] = useAddChannelMutation();
  const [revoke] = useRevokeChannelMutation();
  const [form, setForm] = useState({ name: "", kind: "bank" });
  const [secret, setSecret] = useState<{ name: string; key: string } | null>(null);

  const create = async () => {
    const res = await add(form);
    if ("error" in res) return toast.show(errorText(res.error), "error");
    setSecret({ name: res.data.name, key: res.data.key ?? "" });
    setForm({ name: "", kind: "bank" });
  };

  return (
    <Page title="Payment channels" subtitle="Partners that validate a student's PRN and report the payment. Their payments post automatically.">
      {secret && (
        <Alert severity="warning" sx={{ mb: 3 }} onClose={() => setSecret(null)}>
          Key for <b>{secret.name}</b> (shown once; copy it now and give it to the partner securely):
          <Box sx={{ fontFamily: "monospace", wordBreak: "break-all", my: 1 }}>{secret.key}</Box>
        </Alert>
      )}
      <Card sx={{ mb: 3 }}><CardContent>
        <Stack direction={{ xs: "column", sm: "row" }} spacing={1.5}>
          <TextField label="Partner name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <TextField select label="Type" value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })} sx={{ maxWidth: 200 }}>
            <MenuItem value="bank">Bank</MenuItem><MenuItem value="mobile_money">Mobile money</MenuItem><MenuItem value="admissions">Admission portal</MenuItem>
          </TextField>
          <Button variant="contained" onClick={create} sx={{ whiteSpace: "nowrap" }}>Create channel</Button>
        </Stack>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
          The partner calls <code>GET {API_URL}/channel/prn/&lt;PRN&gt;/</code> to validate a PRN, then <code>POST {API_URL}/channel/payments/</code> with the PRN, exact amount and its own transaction reference, sending <code>Authorization: Channel &lt;key&gt;</code>. Repeated notices are safe. An <b>admission portal</b> key lets the university's own portal report applicants: <code>POST {API_URL}/channel/applications/</code> with an <code>external_reference</code>, name, email, programme code and status, and <code>GET {API_URL}/channel/applications/&lt;reference&gt;/</code> to read the status and student number back.
        </Typography>
      </CardContent></Card>
      <Async loading={isLoading} error={error}>
        {data?.length ? (
          <Card><Box sx={{ overflowX: "auto" }}>
            <Table size="small">
              <TableHead><TableRow><TableCell>Partner</TableCell><TableCell>Type</TableCell><TableCell>Key starts</TableCell><TableCell>Last used</TableCell><TableCell /></TableRow></TableHead>
              <TableBody>
                {data.map((c) => (
                  <TableRow key={c.id}>
                    <TableCell>{c.name} {!c.is_active && <Chip size="small" label="revoked" />}</TableCell>
                    <TableCell>{c.kind.replace("_", " ")}</TableCell>
                    <TableCell sx={{ fontFamily: "monospace" }}>{c.key_prefix}…</TableCell>
                    <TableCell>{c.last_used_at ? when(c.last_used_at) : "never"}</TableCell>
                    <TableCell>{c.is_active && <Button size="small" color="error" onClick={async () => { const r = await revoke(c.id); toast.show("error" in r ? errorText(r.error) : "Revoked.", "error" in r ? "error" : "success"); }}>Revoke</Button>}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Box></Card>
        ) : <Empty text="No channels yet. Create one for each bank or mobile-money partner." />}
      </Async>
    </Page>
  );
}
