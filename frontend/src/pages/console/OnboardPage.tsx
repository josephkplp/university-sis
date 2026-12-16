/**
 * Onboard a university onto the hosted service. The result shows the one-time
 * administrator password and the DNS record the university's ICT team must add.
 * Everything else (structure, sign-in, calendar, grading, approvals) the
 * university decides itself in its setup wizard.
 */
import { Alert, Box, Button, Card, CardContent, Stack, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { Link as RouterLink } from "react-router-dom";
import { errorText, useOnboardUniversityMutation } from "../../api/api";
import type { Onboarded } from "../../api/types";
import { Page } from "../../components/Page";
import { DnsTable } from "./UniversityPage";

const EMPTY = { name: "", short_name: "", domain: "", google_workspace_domain: "", admin_first_name: "", admin_last_name: "", admin_email: "" };

export default function OnboardPage() {
  const [form, setForm] = useState(EMPTY);
  const [problem, setProblem] = useState<string | null>(null);
  const [result, setResult] = useState<Onboarded | null>(null);
  const [onboard, { isLoading }] = useOnboardUniversityMutation();
  const field = (key: keyof typeof EMPTY, label: string, extra: object = {}) => (
    <TextField label={label} value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} {...extra} />
  );

  const submit = async () => {
    setProblem(null);
    const res = await onboard(form);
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
            <Button variant="contained" component={RouterLink} to={`/universities/${u.id}`}>Manage {u.short_name}</Button>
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
          <Button variant="contained" size="large" onClick={submit} disabled={isLoading} sx={{ alignSelf: "flex-start" }}>
            {isLoading ? "Creating… (about a minute)" : "Onboard"}
          </Button>
        </Stack>
      </CardContent></Card>
    </Page>
  );
}
