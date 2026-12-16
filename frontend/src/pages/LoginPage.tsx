/**
 * Sign-in to a university: the Student portal (/student), the Staff portal (/staff) or the
 * general /login. The portals only differ in wording and in which sample accounts they list:
 * every person has one account and can use either, so nobody is locked out by the wrong door.
 * On a university's own address (tenantMode "domain") it shows that university's name and asks
 * no key; on a shared address it asks for the key. Google sign-in appears when the university
 * has turned it on (Workspace accounts only). Sample accounts are listed only for examples.
 */
import ArrowBackIcon from "@mui/icons-material/ArrowBack";
import SchoolIcon from "@mui/icons-material/School";
import { Alert, Box, Button, Card, CardContent, Divider, Stack, TextField, Typography } from "@mui/material";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link as RouterLink } from "react-router-dom";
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

export type Portal = "student" | "staff" | "any";

const PORTALS: Record<Portal, { title: string; lead: string; side: string }> = {
  student: {
    title: "Student portal", lead: "Sign in with the email and password your university gave you.",
    side: "Your courses and timetable, results and transcript, fees and payment references, documents and the help desk.",
  },
  staff: {
    title: "Staff portal", lead: "For lecturers, deans, heads, the registry, finance and administrators.",
    side: "Marks and teaching, approvals, admissions, student records, fees and payments, and the university's set-up.",
  },
  any: {
    title: "Sign in", lead: "Use the account your university gave you.",
    side: "Admissions, course registration, results and fees in one place, with the structure, roles and rules set by the university itself.",
  },
};

export default function LoginPage({ site, notice, portal = "any" }: { site?: SiteInfo; notice?: string; portal?: Portal }) {
  const words = PORTALS[portal];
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
        {portal !== "any" && <Typography variant="overline" sx={{ color: "#c9a24b", letterSpacing: 2 }}>{words.title}</Typography>}
        <Typography sx={{ opacity: 0.85, maxWidth: 460, fontSize: "1.1rem" }}>{words.side}</Typography>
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
            <Button component={RouterLink} to="/" size="small" startIcon={<ArrowBackIcon />} sx={{ mb: 1, ml: -1 }}>Home</Button>
            <Typography variant="h5" component="h1" sx={{ mb: 0.5 }}>{words.title}</Typography>
            <Typography color="text.secondary" sx={{ mb: 3 }}>{words.lead}</Typography>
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
                    <Typography variant="caption" color="text.secondary" textAlign="center">
                      Google sign-in works with your {site?.google?.domain} university account only.
                    </Typography>
                  </>
                )}
              </Stack>
            </form>
            {portal !== "any" && (
              <Typography variant="body2" color="text.secondary" sx={{ mt: 2, textAlign: "center" }}>
                {portal === "student" ? "Member of staff? " : "Student? "}
                <RouterLink to={portal === "student" ? "/staff" : "/student"}>
                  {portal === "student" ? "Go to the staff portal" : "Go to the student portal"}
                </RouterLink>
              </Typography>
            )}
            {site?.example && (
              <Alert severity="info" sx={{ mt: 3 }}>
                <b>Demonstration university.</b> Password <b>{site.example.password}</b> for:
                <Box component="ul" sx={{ m: 0, pl: 2.5 }}>
                  {site.example.accounts.filter((a) => portal === "any" || (portal === "student") === /student/i.test(a.role)).map((a) => (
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
