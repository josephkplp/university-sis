/**
 * Platform Console: the University SIS team's own screens, on the platform's own
 * address. Operators onboard universities, manage their web addresses, check
 * DNS, and pause or resume them. University accounts cannot sign in here.
 */
import AddBusinessIcon from "@mui/icons-material/AddBusiness";
import DashboardIcon from "@mui/icons-material/Dashboard";
import HubIcon from "@mui/icons-material/Hub";
import LogoutIcon from "@mui/icons-material/Logout";
import MailIcon from "@mui/icons-material/Mail";
import {
  Alert, AppBar, Box, Button, Card, CardContent, CircularProgress, Container, IconButton, Stack, Tab, Tabs,
  TextField, Toolbar, Typography,
} from "@mui/material";
import { useEffect, useState, type FormEvent } from "react";
import { Link as RouterLink, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { api, errorText, useOperatorLoginMutation, useOperatorMeQuery } from "../../api/api";
import { signedIn, signedOut, universityChosen } from "../../app/authSlice";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import { config } from "../../lib/config";
import EnquiriesPage from "./EnquiriesPage";
import OnboardPage from "./OnboardPage";
import OverviewPage from "./OverviewPage";
import UniversityPage from "./UniversityPage";

function ConsoleLogin() {
  const dispatch = useAppDispatch();
  const university = useAppSelector((s) => s.auth.university);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [problem, setProblem] = useState<string | null>(null);
  const [login, { isLoading }] = useOperatorLoginMutation();

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const res = await login({ email: email.trim(), password });
    if ("error" in res) return setProblem(errorText(res.error));
    dispatch(signedIn({ access: res.data.access, refresh: res.data.refresh, university }));
  };

  return (
    <Box sx={{ minHeight: "100vh", display: "grid", placeItems: "center", p: 2, background: "linear-gradient(160deg, #1b2a4a 0%, #26396a 100%)" }}>
      <Card sx={{ width: "100%", maxWidth: 420 }}>
        <CardContent sx={{ p: { xs: 3, sm: 4 } }}>
          <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1 }}>
            <HubIcon color="secondary" />
            <Typography variant="overline">University SIS</Typography>
          </Stack>
          <Typography variant="h5" component="h1">Platform Console</Typography>
          <Typography color="text.secondary" sx={{ mb: 3 }}>For the team that runs the service. Universities sign in at their own address.</Typography>
          <form onSubmit={submit} noValidate>
            <Stack spacing={2}>
              {problem && <Alert severity="error">{problem}</Alert>}
              <TextField label="Email" type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} />
              <TextField label="Password" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
              <Button type="submit" variant="contained" size="large" disabled={isLoading}>{isLoading ? "Signing in…" : "Sign in"}</Button>
              {config.tenantMode === "key" && (
                <Button size="small" onClick={() => dispatch(universityChosen(config.defaultUniversity))}>
                  Not on the platform team? Go to a university
                </Button>
              )}
            </Stack>
          </form>
        </CardContent>
      </Card>
    </Box>
  );
}

export default function ConsoleApp() {
  const dispatch = useAppDispatch();
  const token = useAppSelector((s) => s.auth.access);
  const me = useOperatorMeQuery(undefined, { skip: !token });
  const { pathname } = useLocation();

  // A university's token (or an expired one) is useless here: start again at the console sign-in.
  useEffect(() => {
    if (token && me.error) dispatch(signedOut());
  }, [dispatch, me.error, token]);

  if (!token) return <ConsoleLogin />;
  if (me.isLoading || !me.data) return <Box sx={{ display: "grid", placeItems: "center", minHeight: "100vh" }}><CircularProgress /></Box>;

  const tab = pathname.startsWith("/console/onboard") ? "onboard" : pathname.startsWith("/console/enquiries") ? "enquiries" : "universities";
  return (
    <Box sx={{ minHeight: "100vh", bgcolor: "background.default" }}>
      <AppBar position="sticky" elevation={0} sx={{ bgcolor: "primary.main" }}>
        <Toolbar sx={{ gap: 1.5 }}>
          <HubIcon sx={{ color: "#c9a24b" }} />
          <Box sx={{ flexGrow: 1 }}>
            <Typography variant="h6" sx={{ lineHeight: 1.1, fontSize: "1.05rem" }}>Platform Console</Typography>
            <Typography variant="caption" sx={{ opacity: 0.75 }}>University SIS · {me.data.email}</Typography>
          </Box>
          <IconButton color="inherit" aria-label="Sign out" onClick={() => { dispatch(signedOut()); dispatch(api.util.resetApiState()); }}>
            <LogoutIcon />
          </IconButton>
        </Toolbar>
        <Tabs value={tab} textColor="inherit" indicatorColor="secondary" sx={{ px: 1 }}>
          <Tab value="universities" label="Universities" icon={<DashboardIcon />} iconPosition="start" component={RouterLink} to="/console" />
          <Tab value="enquiries" label="Enquiries" icon={<MailIcon />} iconPosition="start" component={RouterLink} to="/console/enquiries" />
          <Tab value="onboard" label="Onboard" icon={<AddBusinessIcon />} iconPosition="start" component={RouterLink} to="/console/onboard" />
        </Tabs>
      </AppBar>
      <Container maxWidth="lg" sx={{ py: 4 }}>
        <Routes>
          <Route index element={<OverviewPage />} />
          <Route path="onboard" element={<OnboardPage />} />
          <Route path="enquiries" element={<EnquiriesPage />} />
          <Route path="universities/:id" element={<UniversityPage />} />
          <Route path="*" element={<Navigate to="/console" replace />} />
        </Routes>
      </Container>
    </Box>
  );
}
