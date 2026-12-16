/**
 * The product's home page, on the platform's own address. University SIS is sold to universities
 * by the company that runs it: this page presents the modules, how a university gets started,
 * the two ways to run it and the plans, takes requests for a demonstration or quote (they reach
 * the Platform Console), and lists the universities on the service with a link to each portal,
 * where students and staff sign in. The team's own sign-in (Platform Console) is in the footer.
 */
import AccountTreeIcon from "@mui/icons-material/AccountTree";
import ArrowForwardIcon from "@mui/icons-material/ArrowForward";
import AutoModeIcon from "@mui/icons-material/AutoMode";
import CheckIcon from "@mui/icons-material/Check";
import CloudIcon from "@mui/icons-material/Cloud";
import DescriptionIcon from "@mui/icons-material/Description";
import DnsIcon from "@mui/icons-material/Dns";
import EventNoteIcon from "@mui/icons-material/EventNote";
import FactCheckIcon from "@mui/icons-material/FactCheck";
import GradeIcon from "@mui/icons-material/Grade";
import GroupsIcon from "@mui/icons-material/Groups";
import HowToRegIcon from "@mui/icons-material/HowToReg";
import HubIcon from "@mui/icons-material/Hub";
import LoginIcon from "@mui/icons-material/Login";
import MenuBookIcon from "@mui/icons-material/MenuBook";
import PaymentsIcon from "@mui/icons-material/Payments";
import SchoolIcon from "@mui/icons-material/School";
import SupportAgentIcon from "@mui/icons-material/SupportAgent";
import {
  Alert, AppBar, Box, Button, Card, CardActionArea, CardContent, Chip, Container, Link, MenuItem, Stack, TextField,
  Toolbar, Typography,
} from "@mui/material";
import Grid from "@mui/material/Grid2";
import { useState, type ReactNode } from "react";
import { Link as RouterLink, useNavigate } from "react-router-dom";
import { errorText, useSendEnquiryMutation } from "../../api/api";
import type { DirectoryEntry, SiteInfo } from "../../api/types";
import { universityChosen } from "../../app/authSlice";
import { useAppDispatch } from "../../app/hooks";
import { config } from "../../lib/config";

const NAVY = "linear-gradient(160deg, #1b2a4a 0%, #26396a 100%)";

const MODULES: [ReactNode, string, string, string][] = [
  [<HowToRegIcon />, "Admissions", "Applications, admission and student numbers", "#7b3f99"],
  [<GroupsIcon />, "Students", "Records, biodata, programme changes", "#1f6fb2"],
  [<SchoolIcon />, "Registration", "Courses with every rule checked", "#0f8a7e"],
  [<EventNoteIcon />, "Timetable", "Rooms and times, no clashes", "#3d7d3a"],
  [<GradeIcon />, "Marks & results", "Grades, GPA, transcripts", "#c2552d"],
  [<FactCheckIcon />, "Approvals", "Your chain: Head or Dean, then Registrar", "#9a7421"],
  [<PaymentsIcon />, "Fees & payments", "Invoices, bank and mobile money", "#2b7a4b"],
  [<MenuBookIcon />, "Learning", "Materials, assignments, submissions", "#5a4fcf"],
  [<DescriptionIcon />, "Documents", "Transcripts and certificates anyone can verify", "#a3324f"],
  [<SupportAgentIcon />, "Help desk", "Student questions, answered on time", "#1d7f9c"],
  [<AutoModeIcon />, "Automation", "Invoices and enrolment that run themselves", "#6b6f1f"],
  [<AccountTreeIcon />, "Structure & roles", "Faculties, departments and who may do what", "#44536b"],
];

const STEPS = [
  ["Tell us about your university", "Send the form below. We show you the system with your own faculties and programmes."],
  ["We create your university", "Our team sets up your university at your own address, e.g. sis.youruniversity.ac.ug, and creates your first administrator."],
  ["Your administrator configures it", "A short setup wizard: sign-in (passwords or your Google Workspace), structure, calendar, grading, fees and approvals."],
  ["Staff and students sign in", "At your university's own portal. Your website simply links to it."],
];

const PLANS: { key: string; name: string; who: string; points: string[] }[] = [
  { key: "starter", name: "Starter", who: "Colleges and new institutions, up to 1,000 students",
    points: ["Hosted by us", "Admissions, registration, results, fees", "Email support"] },
  { key: "standard", name: "Standard", who: "Universities up to 10,000 students",
    points: ["Hosted by us", "Every module", "Google Workspace sign-in", "Bank and mobile-money references", "Priority support"] },
  { key: "enterprise", name: "Enterprise", who: "Large or multi-campus universities",
    points: ["Hosted, or on your own server", "Every module", "Integrations with your systems", "Service-level agreement", "Training for your staff"] },
];

function Module({ icon, title, text, colour }: { icon: ReactNode; title: string; text: string; colour: string }) {
  return (
    <Stack alignItems="center" textAlign="center" spacing={1}>
      <Box sx={{ width: 64, height: 64, borderRadius: 3, bgcolor: colour, color: "#fff", display: "grid", placeItems: "center",
        boxShadow: "0 6px 16px rgba(27,42,74,0.18)", "& svg": { fontSize: 32 } }}>{icon}</Box>
      <Typography fontWeight={600}>{title}</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ maxWidth: 200 }}>{text}</Typography>
    </Stack>
  );
}

/** A link to a university's portal: its own address, or its key when everything shares one address. */
function UniversityCard({ u }: { u: DirectoryEntry }) {
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const port = window.location.port ? `:${window.location.port}` : "";
  const body = (
    <CardContent>
      <Stack direction="row" spacing={1.5} alignItems="center">
        <Box sx={{ width: 44, height: 44, borderRadius: 2, background: NAVY, color: "#c9a24b", display: "grid", placeItems: "center", fontWeight: 700, fontSize: "0.8rem", flexShrink: 0 }}>
          {(u.short_name || u.name).slice(0, 4)}
        </Box>
        <Box sx={{ flexGrow: 1, minWidth: 0 }}>
          <Typography fontWeight={600} noWrap title={u.name}>{u.name}</Typography>
          <Typography variant="body2" color="text.secondary" noWrap>{u.address}</Typography>
        </Box>
        {u.is_example && <Chip size="small" label="demo" />}
      </Stack>
      <Typography variant="body2" color="secondary.main" sx={{ mt: 1.5, display: "flex", alignItems: "center", gap: 0.5 }}>
        Go to the portal and sign in <ArrowForwardIcon fontSize="inherit" />
      </Typography>
    </CardContent>
  );
  return (
    <Card sx={{ height: "100%" }}>
      {config.tenantMode === "key"
        ? <CardActionArea sx={{ height: "100%" }} onClick={() => { dispatch(universityChosen(u.address)); navigate("/"); }}>{body}</CardActionArea>
        : <CardActionArea sx={{ height: "100%" }} href={`${window.location.protocol}//${u.address}${port}/`}>{body}</CardActionArea>}
    </Card>
  );
}

const EMPTY = { name: "", email: "", phone: "", institution: "", website: "", students: "", plan: "standard", deployment: "hosted", message: "" };

function EnquiryForm({ plan }: { plan: string }) {
  const [form, setForm] = useState({ ...EMPTY, plan });
  const [send, { isLoading }] = useSendEnquiryMutation();
  const [result, setResult] = useState<{ ok: boolean; text: string } | null>(null);
  const set = (key: keyof typeof EMPTY) => (e: { target: { value: string } }) => setForm({ ...form, [key]: e.target.value });

  const submit = async () => {
    const res = await send({ ...form, students: form.students ? Number(form.students) : null });
    if ("error" in res) return setResult({ ok: false, text: errorText(res.error) });
    setResult({ ok: true, text: res.data.detail });
    setForm({ ...EMPTY, plan });
  };

  if (result?.ok) return <Alert severity="success" sx={{ fontSize: "1rem" }}>{result.text}</Alert>;
  return (
    <Stack spacing={2}>
      {result && <Alert severity="error">{result.text}</Alert>}
      <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
        <TextField label="Your name" value={form.name} onChange={set("name")} />
        <TextField label="Work email" type="email" value={form.email} onChange={set("email")} />
      </Stack>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
        <TextField label="University or college" value={form.institution} onChange={set("institution")} />
        <TextField label="Website" placeholder="www.youruniversity.ac.ug" value={form.website} onChange={set("website")} />
      </Stack>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
        <TextField label="Phone" value={form.phone} onChange={set("phone")} />
        <TextField label="Number of students" type="number" value={form.students} onChange={set("students")} />
      </Stack>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
        <TextField select label="Plan" value={form.plan} onChange={set("plan")}>
          {PLANS.map((p) => <MenuItem key={p.key} value={p.key}>{p.name}</MenuItem>)}
        </TextField>
        <TextField select label="How you would run it" value={form.deployment} onChange={set("deployment")}>
          <MenuItem value="hosted">Hosted by University SIS</MenuItem>
          <MenuItem value="onprem">On our own server</MenuItem>
        </TextField>
      </Stack>
      <TextField label="What would you like to see?" multiline minRows={3} value={form.message} onChange={set("message")} />
      <Button size="large" variant="contained" disabled={isLoading || !form.name || !form.email || !form.institution} onClick={submit}
        sx={{ alignSelf: "flex-start" }}>
        {isLoading ? "Sending…" : "Request a demo"}
      </Button>
    </Stack>
  );
}

export default function PlatformHome({ site }: { site?: SiteInfo }) {
  const [plan, setPlan] = useState("standard");
  const universities = site?.universities ?? [];
  const choose = (key: string) => {
    setPlan(key);
    document.getElementById("contact")?.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <Box sx={{ minHeight: "100vh", bgcolor: "background.default" }}>
      <AppBar position="sticky" elevation={0} sx={{ bgcolor: "primary.main" }}>
        <Toolbar sx={{ gap: 1 }}>
          <HubIcon sx={{ color: "#c9a24b" }} />
          <Typography variant="h6" sx={{ flexGrow: 1 }}>University SIS</Typography>
          {[["#modules", "Modules"], ["#how", "How it works"], ["#plans", "Plans"], ["#universities", "Universities"]].map(([href, label]) => (
            <Button key={href} color="inherit" href={href} sx={{ display: { xs: "none", md: "inline-flex" } }}>{label}</Button>
          ))}
          <Button color="inherit" variant="outlined" startIcon={<LoginIcon />} href="#universities">Sign in</Button>
          <Button variant="contained" color="secondary" href="#contact" sx={{ display: { xs: "none", sm: "inline-flex" } }}>Request a demo</Button>
        </Toolbar>
      </AppBar>

      <Box sx={{ color: "#fff", background: NAVY, py: { xs: 7, md: 10 } }}>
        <Container maxWidth="lg">
          <Grid container spacing={6} alignItems="center">
            <Grid size={{ xs: 12, md: 7 }}>
              <Typography variant="overline" sx={{ color: "#c9a24b", letterSpacing: 2 }}>Student information system for universities</Typography>
              <Typography variant="h2" component="h1" sx={{ fontSize: { xs: "2.2rem", md: "3.3rem" }, mb: 2 }}>
                Run your whole university on one system.
              </Typography>
              <Typography sx={{ opacity: 0.85, fontSize: "1.15rem", mb: 4 }}>
                Admissions, registration, results, fees and documents, configured to your own structure and rules.
                We run it for you, or you run it on your own server.
              </Typography>
              <Stack direction={{ xs: "column", sm: "row" }} spacing={1.5}>
                <Button size="large" variant="contained" color="secondary" href="#contact">Request a demo</Button>
                <Button size="large" variant="outlined" color="inherit" href="#universities">Sign in to your university</Button>
              </Stack>
            </Grid>
            <Grid size={{ xs: 12, md: 5 }} sx={{ display: { xs: "none", md: "block" } }}>
              <Box sx={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 2, p: 3, borderRadius: 4, bgcolor: "rgba(255,255,255,0.06)" }}>
                {MODULES.map(([icon, title, , colour]) => (
                  <Box key={title} title={title} sx={{ aspectRatio: "1", borderRadius: 3, bgcolor: colour, display: "grid", placeItems: "center", "& svg": { fontSize: 30 } }}>{icon}</Box>
                ))}
              </Box>
            </Grid>
          </Grid>
        </Container>
      </Box>

      <Container maxWidth="lg">
        <Box id="modules" sx={{ py: 8, scrollMarginTop: 64 }}>
          <Typography variant="h3" component="h2" textAlign="center" sx={{ fontSize: { xs: "1.8rem", md: "2.4rem" }, mb: 1 }}>Everything a university office needs</Typography>
          <Typography color="text.secondary" textAlign="center" sx={{ mb: 6 }}>Twelve modules that work together. Every university decides its own rules.</Typography>
          <Grid container spacing={5}>
            {MODULES.map(([icon, title, text, colour]) => (
              <Grid key={title} size={{ xs: 6, sm: 4, md: 3 }}><Module icon={icon} title={title} text={text} colour={colour} /></Grid>
            ))}
          </Grid>
        </Box>

        <Box id="how" sx={{ py: 8, scrollMarginTop: 64 }}>
          <Typography variant="h3" component="h2" sx={{ fontSize: { xs: "1.8rem", md: "2.4rem" }, mb: 4 }}>How a university gets started</Typography>
          <Grid container spacing={3}>
            {STEPS.map(([title, text], i) => (
              <Grid key={title} size={{ xs: 12, sm: 6, md: 3 }}>
                <Typography sx={{ fontFamily: '"Source Serif 4", serif', fontSize: "2.4rem", color: "secondary.main", lineHeight: 1 }}>{i + 1}</Typography>
                <Typography fontWeight={600} sx={{ mt: 1 }}>{title}</Typography>
                <Typography variant="body2" color="text.secondary">{text}</Typography>
              </Grid>
            ))}
          </Grid>
          <Grid container spacing={2} sx={{ mt: 5 }}>
            <Grid size={{ xs: 12, md: 6 }}>
              <Card sx={{ height: "100%" }}><CardContent>
                <CloudIcon color="secondary" fontSize="large" />
                <Typography variant="h6" sx={{ my: 1 }}>Hosted by University SIS</Typography>
                <Typography variant="body2" color="text.secondary">We run the servers, backups, security and upgrades. Your ICT team adds one DNS record.</Typography>
              </CardContent></Card>
            </Grid>
            <Grid size={{ xs: 12, md: 6 }}>
              <Card sx={{ height: "100%" }}><CardContent>
                <DnsIcon color="secondary" fontSize="large" />
                <Typography variant="h6" sx={{ my: 1 }}>On your own server</Typography>
                <Typography variant="body2" color="text.secondary">Your ICT team installs it with Docker on campus. Student records never leave the university.</Typography>
              </CardContent></Card>
            </Grid>
          </Grid>
        </Box>

        <Box id="plans" sx={{ py: 8, scrollMarginTop: 64 }}>
          <Typography variant="h3" component="h2" textAlign="center" sx={{ fontSize: { xs: "1.8rem", md: "2.4rem" }, mb: 1 }}>Plans</Typography>
          <Typography color="text.secondary" textAlign="center" sx={{ mb: 5 }}>An annual subscription priced per student. Ask us for a quote for your university.</Typography>
          <Grid container spacing={2}>
            {PLANS.map((p) => (
              <Grid key={p.key} size={{ xs: 12, md: 4 }}>
                <Card sx={{ height: "100%", display: "flex", flexDirection: "column", borderColor: p.key === "standard" ? "secondary.main" : undefined, borderWidth: p.key === "standard" ? 2 : 1 }}>
                  <CardContent sx={{ flexGrow: 1 }}>
                    <Stack direction="row" alignItems="center" spacing={1}>
                      <Typography variant="h5">{p.name}</Typography>
                      {p.key === "standard" && <Chip size="small" color="secondary" label="Most chosen" />}
                    </Stack>
                    <Typography color="text.secondary" sx={{ mb: 2 }}>{p.who}</Typography>
                    {p.points.map((point) => (
                      <Stack key={point} direction="row" spacing={1} sx={{ mb: 0.75 }}>
                        <CheckIcon fontSize="small" color="success" /><Typography variant="body2">{point}</Typography>
                      </Stack>
                    ))}
                  </CardContent>
                  <Box sx={{ p: 2, pt: 0 }}>
                    <Button fullWidth variant={p.key === "standard" ? "contained" : "outlined"} onClick={() => choose(p.key)}>Request a quote</Button>
                  </Box>
                </Card>
              </Grid>
            ))}
          </Grid>
        </Box>

        <Box id="universities" sx={{ py: 8, scrollMarginTop: 64 }}>
          <Typography variant="h3" component="h2" sx={{ fontSize: { xs: "1.8rem", md: "2.4rem" }, mb: 1 }}>Universities on University SIS</Typography>
          <Typography color="text.secondary" sx={{ mb: 4 }}>
            Students and staff sign in at their own university's portal. Choose yours.
          </Typography>
          {universities.length ? (
            <Grid container spacing={2}>
              {universities.map((u) => <Grid key={u.address} size={{ xs: 12, sm: 6, md: 4 }}><UniversityCard u={u} /></Grid>)}
            </Grid>
          ) : <Typography color="text.secondary">The first universities are joining now.</Typography>}
        </Box>

        <Box id="contact" sx={{ py: 8, scrollMarginTop: 64 }}>
          <Grid container spacing={6}>
            <Grid size={{ xs: 12, md: 5 }}>
              <Typography variant="h3" component="h2" sx={{ fontSize: { xs: "1.8rem", md: "2.4rem" }, mb: 2 }}>See it with your own university</Typography>
              <Typography color="text.secondary" sx={{ mb: 2 }}>
                Tell us about your university. We will show you University SIS with your faculties and programmes, and send
                you a quote.
              </Typography>
              <Typography color="text.secondary">Already a customer? Your students and staff sign in at your university's portal; your administrator manages everything there.</Typography>
            </Grid>
            <Grid size={{ xs: 12, md: 7 }}>
              <Card><CardContent sx={{ p: { xs: 2.5, sm: 4 } }}><EnquiryForm key={plan} plan={plan} /></CardContent></Card>
            </Grid>
          </Grid>
        </Box>
      </Container>

      <Box component="footer" sx={{ color: "#fff", background: NAVY, py: 4 }}>
        <Container maxWidth="lg">
          <Stack direction={{ xs: "column", sm: "row" }} justifyContent="space-between" spacing={1}>
            <Typography variant="body2" sx={{ opacity: 0.8 }}>
              University SIS{site?.version ? ` · version ${site.version}` : ""} · student information system for universities
            </Typography>
            <Link component={RouterLink} to="/console" color="inherit" variant="body2" sx={{ opacity: 0.8 }}>Platform team sign-in</Link>
          </Stack>
        </Container>
      </Box>
    </Box>
  );
}
