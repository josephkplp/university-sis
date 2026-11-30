/** Sign-in: email and password, plus Google Workspace when a client ID is configured. */
import SchoolIcon from "@mui/icons-material/School";
import { Alert, Box, Button, Card, CardContent, Divider, Stack, TextField, Typography } from "@mui/material";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { errorText, useGoogleLoginMutation, useLoginMutation } from "../api/api";
import { signedIn } from "../app/authSlice";
import { useAppDispatch, useAppSelector } from "../app/hooks";
import { firstError, loginSchema } from "../lib/schemas";

const GOOGLE_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID;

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

export default function LoginPage() {
  const dispatch = useAppDispatch();
  const defaultUniversity = useAppSelector((s) => s.auth.university);
  const [university, setUniversity] = useState(defaultUniversity);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [problem, setProblem] = useState<string | null>(null);
  const [login, { isLoading }] = useLoginMutation();
  const [googleLogin] = useGoogleLoginMutation();
  const googleBox = useRef<HTMLDivElement>(null);

  // Load Google's sign-in button only when the deployment has a client ID.
  useEffect(() => {
    if (!GOOGLE_ID || !googleBox.current) return;
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.onload = () => {
      const g = (window as unknown as GoogleWindow).google;
      if (!g || !googleBox.current) return;
      g.accounts.id.initialize({
        client_id: GOOGLE_ID,
        callback: async ({ credential }) => {
          // The university key must be stored before the request so the header is set.
          dispatch(signedIn({ access: "", refresh: "", university }));
          const res = await googleLogin({ id_token: credential });
          if ("data" in res && res.data) {
            dispatch(signedIn({ access: res.data.access, refresh: res.data.refresh, university }));
          } else {
            setProblem(errorText(res.error));
          }
        },
      });
      g.accounts.id.renderButton(googleBox.current, { theme: "outline", size: "large", width: 280 });
    };
    document.body.appendChild(script);
    return () => { script.remove(); };
  }, [dispatch, googleLogin, university]);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const check = firstError(loginSchema.safeParse({ university, email, password }));
    if (check) return setProblem(check);
    setProblem(null);
    // Save the university key first: the API layer reads it for the X-University header.
    dispatch(signedIn({ access: "", refresh: "", university: university.trim().toLowerCase() }));
    const res = await login({ email: email.trim(), password });
    if ("data" in res && res.data) {
      dispatch(signedIn({ access: res.data.access, refresh: res.data.refresh, university: university.trim().toLowerCase() }));
    } else {
      setProblem(errorText(res.error));
    }
  };

  return (
    <Box sx={{ minHeight: "100vh", display: "grid", gridTemplateColumns: { md: "1.1fr 1fr" } }}>
      <Box sx={{
        display: { xs: "none", md: "flex" }, flexDirection: "column", justifyContent: "center", p: 8,
        color: "#fff", background: "linear-gradient(160deg, #1b2a4a 0%, #26396a 100%)",
      }}>
        <SchoolIcon sx={{ fontSize: 56, color: "#c9a24b", mb: 2 }} />
        <Typography variant="h3" sx={{ mb: 2 }}>University Student Information System</Typography>
        <Typography sx={{ opacity: 0.85, maxWidth: 460, fontSize: "1.1rem" }}>
          Admissions, course registration, results and fees in one place, with the structure, roles and
          rules set by each university itself.
        </Typography>
      </Box>

      <Box sx={{ display: "grid", placeItems: "center", p: 2 }}>
        <Card sx={{ width: "100%", maxWidth: 420 }}>
          <CardContent sx={{ p: { xs: 3, sm: 4 } }}>
            <Stack alignItems="center" sx={{ mb: 3, display: { md: "none" } }}>
              <SchoolIcon sx={{ fontSize: 40, color: "secondary.main" }} />
            </Stack>
            <Typography variant="h5" component="h1" sx={{ mb: 0.5 }}>Sign in</Typography>
            <Typography color="text.secondary" sx={{ mb: 3 }}>Use the account your university gave you.</Typography>
            <form onSubmit={submit} noValidate>
              <Stack spacing={2}>
                {problem && <Alert severity="error">{problem}</Alert>}
                <TextField label="University key" value={university} onChange={(e) => setUniversity(e.target.value)} helperText="Given by your university, e.g. demo" />
                <TextField label="Email" type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} />
                <TextField label="Password" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
                <Button type="submit" variant="contained" size="large" disabled={isLoading}>
                  {isLoading ? "Signing in…" : "Sign in"}
                </Button>
                {GOOGLE_ID && (
                  <>
                    <Divider>or</Divider>
                    <Box ref={googleBox} sx={{ display: "flex", justifyContent: "center" }} />
                  </>
                )}
              </Stack>
            </form>
            <Alert severity="info" sx={{ mt: 3 }}>
              Trying the demo? Key <b>demo</b>, email <b>student@demo.edu</b>, password <b>Demo@12345</b>.
              Staff: <b>registrar@</b>, <b>finance@</b>, <b>hod@</b>, <b>lecturer@</b>, <b>admin@demo.edu</b>.
            </Alert>
          </CardContent>
        </Card>
      </Box>
    </Box>
  );
}
