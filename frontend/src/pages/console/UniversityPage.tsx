/**
 * One university in the Platform Console: its administrators (the platform team creates the first
 * accounts), addresses and DNS, Google Workspace domain, pause or resume.
 */
import {
  Alert, Button, Card, CardContent, Chip, FormControlLabel, LinearProgress, MenuItem, Stack, Switch, Table, TableBody,
  TableCell, TableHead, TableRow, TextField, Typography,
} from "@mui/material";
import { useState } from "react";
import { useParams } from "react-router-dom";
import {
  errorText, useAddDomainMutation, useAddUniversityAdminMutation, useLazyCheckDomainQuery, usePlatformUniversitiesQuery,
  useRemoveDomainMutation, useResetUniversityAdminMutation, useUniversityAdminsQuery, useUpdateUniversityMutation,
} from "../../api/api";
import type { DnsCheck, DnsRecord, PlatformUniversity } from "../../api/types";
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

/** The university's subscription with the company, and whether it is listed on the home page. */
function Subscription({ u }: { u: PlatformUniversity }) {
  const toast = useToast();
  const [update] = useUpdateUniversityMutation();
  const [plan, setPlan] = useState<string>(u.plan);
  const [paidUntil, setPaidUntil] = useState(u.paid_until ?? "");
  const save = async (body: Record<string, unknown>, ok: string) => {
    const res = await update({ id: u.id, ...body });
    toast.show("error" in res ? errorText(res.error) : ok, "error" in res ? "error" : "success");
  };
  return (
    <Card><CardContent>
      <Typography variant="h6" sx={{ mb: 2 }}>Subscription</Typography>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={1} alignItems={{ sm: "center" }}>
        <TextField size="small" select label="Plan" value={plan} onChange={(e) => setPlan(e.target.value)} sx={{ minWidth: 160 }}>
          <MenuItem value="starter">Starter</MenuItem>
          <MenuItem value="standard">Standard</MenuItem>
          <MenuItem value="enterprise">Enterprise</MenuItem>
        </TextField>
        <TextField size="small" type="date" label="Paid until" value={paidUntil} onChange={(e) => setPaidUntil(e.target.value)}
          slotProps={{ inputLabel: { shrink: true } }} sx={{ maxWidth: 200 }} />
        <Button variant="outlined" onClick={() => save({ plan, paid_until: paidUntil || null }, "Subscription saved.")}>Save</Button>
      </Stack>
      <FormControlLabel sx={{ mt: 2 }} label="Listed on the University SIS home page (with a link to its portal)"
        control={<Switch checked={u.listed} onChange={(e) => save({ listed: e.target.checked }, e.target.checked ? "Listed." : "No longer listed.")} />} />
      <Typography variant="body2" color="text.secondary">
        A university that stops paying is paused with the button above; its data stays until it pays or leaves.
      </Typography>
    </CardContent></Card>
  );
}

/** The university's administrators: the platform team creates them and resets their passwords. */
function Administrators({ u }: { u: PlatformUniversity }) {
  const admins = useUniversityAdminsQuery(u.id);
  const [add, { isLoading }] = useAddUniversityAdminMutation();
  const [reset] = useResetUniversityAdminMutation();
  const [form, setForm] = useState({ email: "", first_name: "", last_name: "", signin: "password" });
  const [problem, setProblem] = useState<string | null>(null);
  const [handover, setHandover] = useState<{ email: string; one_time_password: string | null } | null>(null);
  const workspace = u.google_workspace_domain;

  const create = async () => {
    setProblem(null);
    const res = await add({ id: u.id, ...form });
    if ("error" in res) return setProblem(errorText(res.error));
    setHandover(res.data);
    setForm({ email: "", first_name: "", last_name: "", signin: "password" });
  };

  return (
    <Card><CardContent>
      <Typography variant="h6">University administrators</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Only the platform team creates these accounts. An administrator then registers the university's own staff
        (People) and students (Admissions).
      </Typography>
      {handover && (
        <Alert severity="success" sx={{ mb: 2 }} onClose={() => setHandover(null)}>
          Send to <b>{handover.email}</b>:{" "}
          {handover.one_time_password
            ? <>one-time password <b style={{ fontFamily: "monospace" }}>{handover.one_time_password}</b> (shown once; they choose their own at first sign-in).</>
            : <>sign in with Google using their {workspace} account.</>}
          {" "}Address: <b>{u.domains[0]?.domain}</b>
        </Alert>
      )}
      <Async loading={admins.isLoading} error={admins.error}>
        <Table size="small" sx={{ mb: 2 }}>
          <TableHead><TableRow>
            <TableCell>Administrator</TableCell><TableCell>Signs in with</TableCell><TableCell>Last sign-in</TableCell><TableCell />
          </TableRow></TableHead>
          <TableBody>
            {(admins.data ?? []).map((a) => (
              <TableRow key={a.id}>
                <TableCell>{a.name !== a.email ? <>{a.name}<br /></> : null}<Typography variant="body2" color="text.secondary">{a.email}</Typography></TableCell>
                <TableCell>
                  {a.signin === "google" ? "Google Workspace" : a.must_change_password ? "One-time password (not used yet)" : "Password"}
                </TableCell>
                <TableCell>{a.last_login ? new Date(a.last_login).toLocaleString() : "Never"}</TableCell>
                <TableCell align="right">
                  <Button size="small" onClick={async () => {
                    if (!window.confirm(`Give ${a.email} a new one-time password? The old one stops working.`)) return;
                    const res = await reset({ id: u.id, user: a.id });
                    if ("error" in res) setProblem(errorText(res.error));
                    else setHandover(res.data);
                  }}>New password</Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Async>
      {problem && <Alert severity="error" sx={{ mb: 2 }}>{problem}</Alert>}
      <Typography fontWeight={600} sx={{ mb: 1 }}>Add an administrator</Typography>
      <Stack direction={{ xs: "column", md: "row" }} spacing={1}>
        <TextField size="small" label="First name" value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} />
        <TextField size="small" label="Last name" value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} />
        <TextField size="small" label="Email" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })}
          placeholder={workspace ? `name@${workspace}` : "name@university.ac.ug"} />
        <TextField size="small" select label="Signs in with" value={form.signin} sx={{ minWidth: 200 }}
          onChange={(e) => setForm({ ...form, signin: e.target.value })}>
          <MenuItem value="password">One-time password</MenuItem>
          <MenuItem value="google" disabled={!workspace}>Google Workspace{workspace ? ` (${workspace})` : " (set the domain below)"}</MenuItem>
        </TextField>
        <Button variant="contained" disabled={isLoading || !form.email} onClick={create}>Add</Button>
      </Stack>
    </CardContent></Card>
  );
}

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

            <Subscription u={u} />

            <Administrators u={u} />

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
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Only accounts of this Google Workspace domain can sign in with Google (personal Gmail accounts cannot).
                The university can also set this itself in its setup wizard.
              </Typography>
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
