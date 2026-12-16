/**
 * Onboard a university onto the hosted service. The result shows the one-time
 * administrator password and the DNS record the university's ICT team must add.
 * Everything else (structure, sign-in, calendar, grading, approvals) the
 * university decides itself in its setup wizard.
 */
import { Alert, Box, Button, Card, CardContent, MenuItem, Stack, TextField, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import { Link as RouterLink, useSearchParams } from "react-router-dom";
import { errorText, useEnquiriesQuery, useOnboardUniversityMutation } from "../../api/api";
import type { Onboarded } from "../../api/types";
import { Page } from "../../components/Page";
import { DnsTable } from "./UniversityPage";

/** One year from today, the usual first subscription period. */
const nextYear = () => { const d = new Date(); d.setFullYear(d.getFullYear() + 1); return d.toISOString().slice(0, 10); };
const EMPTY = {
  name: "", short_name: "", domain: "", google_workspace_domain: "", admin_first_name: "", admin_last_name: "",
  admin_email: "", plan: "standard", paid_until: nextYear(),
};

export default function OnboardPage() {
  const [form, setForm] = useState(EMPTY);
  const [problem, setProblem] = useState<string | null>(null);
  const [result, setResult] = useState<Onboarded | null>(null);
  const [onboard, { isLoading }] = useOnboardUniversityMutation();
  const [params] = useSearchParams();
  const enquiryId = Number(params.get("enquiry")) || null;
  const enquiries = useEnquiriesQuery(undefined, { skip: !enquiryId });
  const enquiry = enquiries.data?.find((e) => e.id === enquiryId);

  // Onboarding from an enquiry: start from what the university told us.
  useEffect(() => {
    if (!enquiry) return;
    const [first, ...rest] = enquiry.name.split(" ");
    const host = enquiry.website.replace(/^https?:\/\//, "").replace(/^www\./, "").split("/")[0];
    setForm((f) => ({
      ...f, name: enquiry.institution, admin_email: enquiry.email, admin_first_name: first ?? "",
      admin_last_name: rest.join(" "), plan: enquiry.plan, domain: host ? `sis.${host}` : f.domain,
      google_workspace_domain: host || f.google_workspace_domain,
    }));
  }, [enquiry]);
  const field = (key: keyof typeof EMPTY, label: string, extra: object = {}) => (
    <TextField label={label} value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} {...extra} />
  );

  const submit = async () => {
    setProblem(null);
    const res = await onboard({ ...form, paid_until: form.paid_until || null, enquiry: enquiryId });
    if ("error" in res) return setProblem(errorText(res.error));
    setResult(res.data);
    setForm(EMPTY);
  };

  if (result) {
    const u = result.university;
    return (
      <Page title={`${u.name} is on board`} subtitle="Send the administrator these details through a safe channel. The password is shown only once.">
        <Stack spacing={3}>
          <Card><CardContent>
            <Typography variant="h6" sx={{ mb: 1 }}>1 · First administrator</Typography>
            <Typography>Email: <b>{result.admin.email}</b></Typography>
            <Typography>One-time password: <Box component="code" sx={{ fontSize: "1.1rem", bgcolor: "action.hover", px: 1, borderRadius: 1 }}>{result.admin.one_time_password}</Box></Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>They must choose a new password at first sign-in, then the setup wizard opens.</Typography>
          </CardContent></Card>
          <Card><CardContent>
            <Typography variant="h6" sx={{ mb: 1 }}>2 · DNS record for their ICT team</Typography>
            {u.dns?.length ? <DnsTable records={u.dns} /> : <Alert severity="info">This address needs no DNS record (local or key address).</Alert>}
          </CardContent></Card>
          <Stack direction="row" spacing={1}>
            <Button variant="contained" component={RouterLink} to={`/console/universities/${u.id}`}>Manage {u.short_name}</Button>
            <Button onClick={() => setResult(null)}>Onboard another</Button>
          </Stack>
        </Stack>
      </Page>
    );
  }

  return (
    <Page title="Onboard a university" subtitle="Create the university's space on the hosted service. It configures itself afterwards in its setup wizard.">
      <Card sx={{ maxWidth: 640 }}><CardContent sx={{ p: { xs: 2.5, sm: 4 } }}>
        <Stack spacing={2}>
          {problem && <Alert severity="error">{problem}</Alert>}
          {enquiry && <Alert severity="info">From the enquiry of <b>{enquiry.name}</b> ({enquiry.institution}). Check the details before you create it.</Alert>}
          <Typography fontWeight={600}>The university</Typography>
          {field("name", "Full name", { placeholder: "Nexus International University" })}
          {field("short_name", "Short name", { placeholder: "NIU", helperText: "Also used for its private database area (schema)." })}
          {field("domain", "Its web address", { placeholder: "sis.niu.ac.ug", helperText: "A subdomain of the domain the university already owns." })}
          {field("google_workspace_domain", "Google Workspace domain (optional)", { placeholder: "niu.ac.ug" })}
          <Typography fontWeight={600} sx={{ pt: 1 }}>First administrator</Typography>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            {field("admin_first_name", "First name", { fullWidth: true })}
            {field("admin_last_name", "Last name", { fullWidth: true })}
          </Stack>
          {field("admin_email", "Email", { type: "email" })}
          <Typography fontWeight={600} sx={{ pt: 1 }}>Subscription</Typography>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField select label="Plan" value={form.plan} onChange={(e) => setForm({ ...form, plan: e.target.value })} fullWidth>
              <MenuItem value="starter">Starter</MenuItem>
              <MenuItem value="standard">Standard</MenuItem>
              <MenuItem value="enterprise">Enterprise</MenuItem>
            </TextField>
            {field("paid_until", "Paid until", { type: "date", fullWidth: true, slotProps: { inputLabel: { shrink: true } } })}
          </Stack>
          <Button variant="contained" size="large" onClick={submit} disabled={isLoading} sx={{ alignSelf: "flex-start" }}>
            {isLoading ? "Creating… (about a minute)" : "Onboard"}
          </Button>
        </Stack>
      </CardContent></Card>
    </Page>
  );
}
