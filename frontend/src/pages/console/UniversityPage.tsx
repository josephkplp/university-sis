/** One university in the Platform Console: addresses and DNS, Google domain, pause or resume. */
import {
  Alert, Button, Card, CardContent, Chip, FormControlLabel, LinearProgress, Stack, Switch, Table, TableBody, TableCell,
  TableHead, TableRow, TextField, Typography,
} from "@mui/material";
import { useState } from "react";
import { useParams } from "react-router-dom";
import {
  errorText, useAddDomainMutation, useLazyCheckDomainQuery, usePlatformUniversitiesQuery, useRemoveDomainMutation,
  useUpdateUniversityMutation,
} from "../../api/api";
import type { DnsCheck, DnsRecord } from "../../api/types";
import { Async, Page } from "../../components/Page";
import { useToast } from "../../components/Toast";

export function DnsTable({ records }: { records: DnsRecord[] }) {
  return (
    <Table size="small">
      <TableHead><TableRow><TableCell>Type</TableCell><TableCell>Name</TableCell><TableCell>Value</TableCell></TableRow></TableHead>
      <TableBody>
        {records.map((r) => (
          <TableRow key={r.name}><TableCell>{r.type}</TableCell><TableCell>{r.name}</TableCell><TableCell sx={{ wordBreak: "break-all" }}>{r.value}</TableCell></TableRow>
        ))}
      </TableBody>
    </Table>
  );
}

const STATUS: Record<DnsCheck["status"], ["success" | "warning" | "error" | "info", string]> = {
  ok: ["success", "Points here."],
  missing: ["warning", "No record yet."],
  elsewhere: ["error", "Points to another server."],
  unknown: ["info", "Resolves; set PLATFORM_CNAME_TARGET or PLATFORM_PUBLIC_IPS to compare."],
};

export default function UniversityPage() {
  const toast = useToast();
  const { id } = useParams();
  const list = usePlatformUniversitiesQuery();
  const u = list.data?.find((x) => String(x.id) === id);
  const [update] = useUpdateUniversityMutation();
  const [addDomain] = useAddDomainMutation();
  const [removeDomain] = useRemoveDomainMutation();
  const [check, checked] = useLazyCheckDomainQuery();
  const [domain, setDomain] = useState("");
  const [primary, setPrimary] = useState(true);
  const [google, setGoogle] = useState<string | null>(null);

  const report = (res: { error?: unknown }, ok: string) => toast.show(res.error ? errorText(res.error) : ok, res.error ? "error" : "success");

  return (
    <Async loading={list.isLoading} error={list.error}>
      {!u ? <Alert severity="warning">University not found.</Alert> : (
        <Page title={u.name} subtitle={`${u.short_name} · schema ${u.schema_name} · since ${u.created_on}`}
          actions={
            <Button color={u.is_active ? "warning" : "primary"} variant="outlined"
              onClick={async () => {
                if (u.is_active && !window.confirm(`Pause ${u.name}? Nobody there can sign in until you resume it.`)) return;
                report(await update({ id: u.id, is_active: !u.is_active }), u.is_active ? "Paused." : "Resumed.");
              }}>
              {u.is_active ? "Pause university" : "Resume university"}
            </Button>
          }>
          <Stack spacing={3}>
            <Stack direction="row" spacing={1}>
              <Chip color={u.is_active ? "primary" : "warning"} label={u.is_active ? "Active" : "Paused"} />
              <Chip color={u.setup.complete ? "success" : "default"} label={u.setup.complete ? "Setup complete" : `Setup: ${u.setup.done} of ${u.setup.total} steps`} />
              <Chip variant="outlined" label={`${u.people.users} users · ${u.people.students} students`} />
            </Stack>

            <Card><CardContent>
              <Typography variant="h6" sx={{ mb: 1 }}>Web addresses</Typography>
              <Table size="small" sx={{ mb: 2 }}>
                <TableBody>
                  {u.domains.map((d) => (
                    <TableRow key={d.id}>
                      <TableCell>{d.domain} {d.is_primary && <Chip size="small" label="primary" sx={{ ml: 1 }} />}</TableCell>
                      <TableCell align="right">
                        <Button size="small" onClick={() => check(d.id)}>Check DNS</Button>
                        <Button size="small" color="error" onClick={async () => report(await removeDomain(d.id), "Address removed.")}>Remove</Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              {checked.isFetching && <LinearProgress sx={{ mb: 2 }} />}
              {checked.data && !checked.isFetching && (
                <Alert severity={STATUS[checked.data.status][0]} sx={{ mb: 2 }}>
                  <b>{checked.data.domain}</b>: {STATUS[checked.data.status][1]}
                  {checked.data.found.length > 0 && ` Now resolves to ${checked.data.found.join(", ")}.`}
                  {checked.data.status !== "ok" && <> Add: {checked.data.record.type} {checked.data.record.name} → {checked.data.record.value}</>}
                </Alert>
              )}
              <Stack direction={{ xs: "column", sm: "row" }} spacing={1} alignItems={{ sm: "center" }}>
                <TextField size="small" label="Add an address" placeholder="sis.example.ac.ug" value={domain} onChange={(e) => setDomain(e.target.value)} />
                <FormControlLabel control={<Switch checked={primary} onChange={(e) => setPrimary(e.target.checked)} />} label="Make primary" />
                <Button variant="contained" onClick={async () => {
                  const res = await addDomain({ id: u.id, domain, make_primary: primary });
                  report(res, "Address added.");
                  if (!("error" in res)) setDomain("");
                }}>Add</Button>
              </Stack>
              {u.dns && u.dns.length > 0 && (
                <>
                  <Typography fontWeight={600} sx={{ mt: 3, mb: 1 }}>Records their ICT team adds</Typography>
                  <DnsTable records={u.dns} />
                </>
              )}
            </CardContent></Card>

            <Card><CardContent>
              <Typography variant="h6" sx={{ mb: 1 }}>Google Workspace sign-in</Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>The university can also set this itself in its setup wizard.</Typography>
              <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
                <TextField size="small" label="Workspace domain" placeholder="niu.ac.ug" value={google ?? u.google_workspace_domain}
                  onChange={(e) => setGoogle(e.target.value)} helperText="Empty turns Google sign-in off" />
                <Button variant="outlined" onClick={async () => report(await update({ id: u.id, google_workspace_domain: google ?? u.google_workspace_domain }), "Saved.")}>Save</Button>
              </Stack>
            </CardContent></Card>
          </Stack>
        </Page>
      )}
    </Async>
  );
}
