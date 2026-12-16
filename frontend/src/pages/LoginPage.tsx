/**
 * Sign-in. On a university's own address (tenantMode "domain") it shows that
 * university's name and asks no key; on a shared address it asks for the key.
 * Google sign-in appears when the university has turned it on. Sample accounts
 * are listed only for example universities.
 */
import SchoolIcon from "@mui/icons-material/School";
import { Alert, Box, Button, Card, CardContent, Divider, Stack, TextField, Typography } from "@mui/material";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { errorText, useGoogleLoginMutation, useLoginMutation } from "../api/api";
import type { SiteInfo } from "../api/types";
import { signedIn, universityChosen } from "../app/authSlice";
import { useAppDispatch, useAppSelector } from "../app/hooks";
import { config } from "../lib/config";
import { firstError, loginSchema } from "../lib/schemas";

interface GoogleWindow {
  google?: {
    accounts: {
      id: {
        initialize: (o: { client_id: string; callback: (r: { credential: string }) => void }) => void;
        renderButton: (el: HTMLElement, o: Record<string, unknown>) => void;
      };
    };
  };
}

export default function LoginPage({ site, notice }: { site?: SiteInfo; notice?: string }) {
  const dispatch = useAppDispatch();
  const askKey = config.tenantMode === "key";
  const defaultUniversity = useAppSelector((s) => s.auth.university);
  const [university, setUniversity] = useState(defaultUniversity);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [problem, setProblem] = useState<string | null>(null);
  const [login, { isLoading }] = useLoginMutation();
  const [googleLogin] = useGoogleLoginMutation();
  const googleBox = useRef<HTMLDivElement>(null);
  const googleId = site?.google?.enabled ? site.google.client_id || config.googleClientId : "";
  const key = askKey ? university.trim().toLowerCase() : defaultUniversity;

  // Load Google's sign-in button only when this university uses Google sign-in.
  useEffect(() => {
    if (!googleId || !googleBox.current) return;
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.onload = () => {
      const g = (window as unknown as GoogleWindow).google;
      if (!g || !googleBox.current) return;
      g.accounts.id.initialize({
        client_id: googleId,
        callback: async ({ credential }) => {
          // The university key must be stored before the request so the header is set.
          dispatch(signedIn({ access: "", refresh: "", university: key }));
          const res = await googleLogin({ id_token: credential });
          if ("data" in res && res.data) {
            dispatch(signedIn({ access: res.data.access, refresh: res.data.refresh, university: key }));
          } else {
            setProblem(errorText(res.error));
          }
        },
      });
      g.accounts.id.renderButton(googleBox.current, { theme: "outline", size: "large", width: 280 });
    };
    document.body.appendChild(script);
    return () => { script.remove(); };
  }, [dispatch, googleLogin, googleId, key]);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const check = firstError(loginSchema.safeParse({ university: key || "-", email, password }));
    if (check) return setProblem(check);
    setProblem(null);
    // Save the university key first: the API layer reads it for the X-University header.
    dispatch(signedIn({ access: "", refresh: "", university: key }));
    const res = await login({ email: email.trim(), password });
    if ("data" in res && res.data) {
      dispatch(signedIn({ access: res.data.access, refresh: res.data.refresh, university: key }));
    } else {
      setProblem(errorText(res.error));
    }
  };

  const name = site?.name ?? "University Student Information System";
  return (
    <Box sx={{ minHeight: "100vh", display: "grid", gridTemplateColumns: { md: "1.1fr 1fr" } }}>
      <Box sx={{
        display: { xs: "none", md: "flex" }, flexDirection: "column", justifyContent: "center", p: 8,
        color: "#fff", background: "linear-gradient(160deg, #1b2a4a 0%, #26396a 100%)",
      }}>
        <SchoolIcon sx={{ fontSize: 56, color: "#c9a24b", mb: 2 }} />
        <Typography variant="h3" sx={{ mb: 2 }}>{name}</Typography>
        <Typography sx={{ opacity: 0.85, maxWidth: 460, fontSize: "1.1rem" }}>
          Admissions, course registration, results and fees in one place, with the structure, roles and
          rules set by the university itself.
        </Typography>
        <Typography variant="caption" sx={{ opacity: 0.6, mt: 4 }}>
          {site?.product ?? "University SIS"} · {site?.mode === "onprem" ? "run by the university on its own server" : "hosted service"}
        </Typography>
      </Box>

      <Box sx={{ display: "grid", placeItems: "center", p: 2 }}>
        <Card sx={{ width: "100%", maxWidth: 420 }}>
          <CardContent sx={{ p: { xs: 3, sm: 4 } }}>
            <Stack alignItems="center" sx={{ mb: 3, display: { md: "none" } }}>
              <SchoolIcon sx={{ fontSize: 40, color: "secondary.main" }} />
              {site?.name && <Typography variant="h6" textAlign="center" sx={{ mt: 1 }}>{site.name}</Typography>}
            </Stack>
            <Typography variant="h5" component="h1" sx={{ mb: 0.5 }}>Sign in</Typography>
            <Typography color="text.secondary" sx={{ mb: 3 }}>Use the account your university gave you.</Typography>
            {notice && <Alert severity="warning" sx={{ mb: 2 }}>{notice}</Alert>}
            <form onSubmit={submit} noValidate>
              <Stack spacing={2}>
                {problem && <Alert severity="error">{problem}</Alert>}
                {askKey && (
                  <TextField label="University key" value={university} onChange={(e) => setUniversity(e.target.value)}
                    onBlur={() => key && key !== defaultUniversity && dispatch(universityChosen(key))}
                    helperText="Given by your university, e.g. niu or demo. Platform team: platform" />
                )}
                <TextField label="Email" type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} />
                <TextField label="Password" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
                <Button type="submit" variant="contained" size="large" disabled={isLoading}>
                  {isLoading ? "Signing in…" : "Sign in"}
                </Button>
                {googleId && (
                  <>
                    <Divider>or</Divider>
                    <Box ref={googleBox} sx={{ display: "flex", justifyContent: "center" }} />
                  </>
                )}
              </Stack>
            </form>
            {site?.example && (
              <Alert severity="info" sx={{ mt: 3 }}>
                <b>Demonstration university.</b> Password <b>{site.example.password}</b> for:
                <Box component="ul" sx={{ m: 0, pl: 2.5 }}>
                  {site.example.accounts.map((a) => (
                    <li key={a.email}>{a.role}: <b>{a.email}</b></li>
                  ))}
                </Box>
              </Alert>
            )}
          </CardContent>
        </Card>
      </Box>
    </Box>
  );
}
