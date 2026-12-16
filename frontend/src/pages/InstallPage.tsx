/**
 * On-premise first run: shown on a brand-new installation until its university
 * exists. The setup code printed in the server log proves the person installing
 * has access to the server. After this, the university's setup wizard takes over.
 */
import DnsIcon from "@mui/icons-material/Dns";
import { Alert, Box, Button, Card, CardContent, Container, Stack, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { api, errorText, useInstallMutation } from "../api/api";
import { useAppDispatch } from "../app/hooks";

const EMPTY = {
  setup_code: "", name: "", short_name: "", domain: typeof window !== "undefined" ? window.location.hostname : "",
  admin_first_name: "", admin_last_name: "", admin_email: "", admin_password: "", confirm: "",
};

export default function InstallPage() {
  const dispatch = useAppDispatch();
  const [form, setForm] = useState(EMPTY);
  const [problem, setProblem] = useState<string | null>(null);
  const [installed, setInstalled] = useState<string | null>(null);
  const [install, { isLoading }] = useInstallMutation();
  const field = (key: keyof typeof EMPTY, label: string, extra: object = {}) => (
    <TextField label={label} value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} {...extra} />
  );

  const submit = async () => {
    if (form.admin_password !== form.confirm) return setProblem("The two passwords are different.");
    setProblem(null);
    const { confirm: _confirm, ...body } = form;
    const res = await install(body);
    if ("error" in res) return setProblem(errorText(res.error));
    setInstalled(res.data.admin_email);
  };

  return (
    <Box sx={{ minHeight: "100vh", py: 6, background: "linear-gradient(180deg, #eef1f7 0%, #f7f5ef 100%)" }}>
      <Container maxWidth="sm">
        <Stack direction="row" spacing={1.5} alignItems="center" sx={{ mb: 1 }}>
          <DnsIcon color="secondary" fontSize="large" />
          <Typography variant="h4" component="h1">Install University SIS</Typography>
        </Stack>
        <Typography color="text.secondary" sx={{ mb: 3 }}>
          This server runs on your own premises. Create your university and its first administrator; the setup
          wizard then asks how your university works.
        </Typography>
        <Card><CardContent sx={{ p: { xs: 2.5, sm: 4 } }}>
          {installed ? (
            <Stack spacing={2}>
              <Alert severity="success">Your university is ready. Sign in as <b>{installed}</b> to continue with the setup wizard.</Alert>
              <Button variant="contained" onClick={() => dispatch(api.util.resetApiState())}>Go to sign-in</Button>
            </Stack>
          ) : (
            <Stack spacing={2}>
              {problem && <Alert severity="error">{problem}</Alert>}
              <Typography fontWeight={600}>1 · Prove you run this server</Typography>
              {field("setup_code", "Setup code", {
                helperText: "Printed in the server log. Show it with: docker compose logs api | grep -A3 'SETUP'",
                placeholder: "XXXX-XXXX-XXXX",
              })}
              <Typography fontWeight={600} sx={{ pt: 1 }}>2 · Your university</Typography>
              {field("name", "Full name", { placeholder: "Nexus International University" })}
              {field("short_name", "Short name", { placeholder: "NIU" })}
              {field("domain", "Web address people will use", { helperText: "For example sis.niu.ac.ug. Any address that reaches this server will work." })}
              <Typography fontWeight={600} sx={{ pt: 1 }}>3 · First administrator</Typography>
              <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
                {field("admin_first_name", "First name", { fullWidth: true })}
                {field("admin_last_name", "Last name", { fullWidth: true })}
              </Stack>
              {field("admin_email", "Email", { type: "email" })}
              {field("admin_password", "Password", { type: "password", helperText: "At least 8 characters" })}
              {field("confirm", "Password again", { type: "password" })}
              <Button variant="contained" size="large" onClick={submit} disabled={isLoading}>
                {isLoading ? "Creating your university… (about a minute)" : "Install"}
              </Button>
            </Stack>
          )}
        </CardContent></Card>
      </Container>
    </Box>
  );
}
