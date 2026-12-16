/**
 * A university's public home page (its own address, before anyone signs in): what the portal is
 * for, links to sign-in and certificate verification, the current term, and the programmes,
 * grouped by faculty, read from the university's own structure.
 */
import AssignmentTurnedInIcon from "@mui/icons-material/AssignmentTurnedIn";
import BadgeIcon from "@mui/icons-material/Badge";
import LoginIcon from "@mui/icons-material/Login";
import SchoolIcon from "@mui/icons-material/School";
import SearchIcon from "@mui/icons-material/Search";
import VerifiedIcon from "@mui/icons-material/Verified";
import {
  Alert, AppBar, Box, Button, Card, CardActionArea, CardContent, Chip, Container, InputAdornment, Stack, TextField,
  Toolbar, Typography,
} from "@mui/material";
import Grid from "@mui/material/Grid2";
import { useMemo, useState, type ReactNode } from "react";
import { Link as RouterLink } from "react-router-dom";
import type { SiteInfo } from "../../api/types";
import { useAppSelector } from "../../app/hooks";
import { config } from "../../lib/config";

const LEVEL_ORDER = ["Certificate", "Diploma", "Bachelor's", "Postgraduate Diploma", "Master's", "Doctorate", "Other"];

function years(terms: number, termsPerYear: number) {
  const value = terms / termsPerYear;
  return value === 1 ? "1 year" : `${Number.isInteger(value) ? value : value.toFixed(1)} years`;
}

function Door({ icon, title, text, to }: { icon: ReactNode; title: string; text: string; to: string }) {
  return (
    <Card sx={{ height: "100%" }}>
      <CardActionArea component={RouterLink} to={to} sx={{ height: "100%", p: 1 }}>
        <CardContent>
          <Box sx={{ color: "secondary.main", mb: 1 }}>{icon}</Box>
          <Typography variant="h6" sx={{ mb: 0.5 }}>{title}</Typography>
          <Typography variant="body2" color="text.secondary">{text}</Typography>
        </CardContent>
      </CardActionArea>
    </Card>
  );
}

export default function UniversityHome({ site }: { site?: SiteInfo }) {
  const key = useAppSelector((s) => s.auth.university);
  const [query, setQuery] = useState("");
  const [level, setLevel] = useState<string | null>(null);
  const catalogue = site?.catalogue;
  const verify = config.tenantMode === "key" ? `/verify?u=${encodeURIComponent(key)}` : "/verify";
  const termsPerYear = catalogue?.terms_per_year ?? 2;

  const levels = useMemo(() => {
    const found = new Set(catalogue?.faculties.flatMap((f) => f.programmes.map((p) => p.level)) ?? []);
    return LEVEL_ORDER.filter((l) => found.has(l));
  }, [catalogue]);

  const faculties = (catalogue?.faculties ?? []).map((f) => ({
    ...f,
    programmes: f.programmes.filter((p) =>
      (!level || p.level === level) && `${p.name} ${p.code}`.toLowerCase().includes(query.toLowerCase())),
  })).filter((f) => f.programmes.length);
  const total = catalogue?.faculties.reduce((n, f) => n + f.programmes.length, 0) ?? 0;

  return (
    <Box sx={{ minHeight: "100vh", bgcolor: "background.default" }}>
      <AppBar position="sticky" elevation={0} sx={{ bgcolor: "primary.main" }}>
        <Toolbar sx={{ gap: 1.5 }}>
          <SchoolIcon sx={{ color: "#c9a24b" }} />
          <Typography variant="h6" sx={{ flexGrow: 1, fontSize: { xs: "1rem", sm: "1.15rem" } }} noWrap>
            {site?.short_name || site?.name}
          </Typography>
          <Button color="inherit" href="#programmes" sx={{ display: { xs: "none", sm: "inline-flex" } }}>Programmes</Button>
          <Button color="inherit" component={RouterLink} to={verify} sx={{ display: { xs: "none", sm: "inline-flex" } }}>Verify a document</Button>
          <Button variant="contained" color="secondary" startIcon={<LoginIcon />} component={RouterLink} to="/login">Sign in</Button>
        </Toolbar>
      </AppBar>

      <Box sx={{ color: "#fff", background: "linear-gradient(160deg, #1b2a4a 0%, #26396a 100%)", py: { xs: 6, md: 9 } }}>
        <Container maxWidth="lg">
          <Typography variant="overline" sx={{ color: "#c9a24b", letterSpacing: 2 }}>Student and staff portal</Typography>
          <Typography variant="h2" component="h1" sx={{ fontSize: { xs: "2rem", md: "3rem" }, maxWidth: 820, mb: 2 }}>
            {site?.name}
          </Typography>
          <Typography sx={{ opacity: 0.85, maxWidth: 640, fontSize: "1.1rem", mb: 4 }}>
            Register for your courses, follow your results and fees, request transcripts, and get help from the
            university's offices, all in one place.
          </Typography>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={1.5}>
            <Button size="large" variant="contained" color="secondary" component={RouterLink} to="/student">Student portal</Button>
            <Button size="large" variant="contained" color="inherit" sx={{ color: "primary.main" }} component={RouterLink} to="/staff">Staff portal</Button>
            <Button size="large" variant="outlined" color="inherit" component={RouterLink} to={verify}>Verify a transcript or certificate</Button>
          </Stack>
          {catalogue?.current_term && (
            <Stack direction="row" spacing={1} sx={{ mt: 4, flexWrap: "wrap", gap: 1 }}>
              <Chip label={`Current term: ${catalogue.current_term.name}`} sx={{ bgcolor: "rgba(255,255,255,0.12)", color: "#fff" }} />
              <Chip
                label={catalogue.current_term.registration_open ? "Course registration is open" : "Course registration is closed"}
                sx={{ bgcolor: catalogue.current_term.registration_open ? "#2e7d32" : "rgba(255,255,255,0.12)", color: "#fff" }}
              />
            </Stack>
          )}
        </Container>
      </Box>

      <Container maxWidth="lg" sx={{ py: 5 }}>
        {site?.example && (
          <Alert severity="info" sx={{ mb: 4 }}>
            <b>Demonstration.</b> This example is modelled on public information about the university; the people,
            course units, marks and payments are invented. Sample accounts are listed on the{" "}
            <RouterLink to="/student">Student portal</RouterLink> and the <RouterLink to="/staff">Staff portal</RouterLink>.
          </Alert>
        )}

        <Grid container spacing={2} sx={{ mb: 6 }}>
          <Grid size={{ xs: 12, md: 4 }}>
            <Door icon={<BadgeIcon fontSize="large" />} title="Student portal" to="/student"
              text="Courses and timetable, results and transcript, fees and payment references, documents and the help desk." />
          </Grid>
          <Grid size={{ xs: 12, md: 4 }}>
            <Door icon={<AssignmentTurnedInIcon fontSize="large" />} title="Staff portal" to="/staff"
              text="Marks and teaching, approvals, admissions, student records, fees and payments, set-up for administrators." />
          </Grid>
          <Grid size={{ xs: 12, md: 4 }}>
            <Door icon={<VerifiedIcon fontSize="large" />} title="Employers and other institutions" to={verify}
              text="Check that a transcript, certificate or letter issued by the university is genuine, using the code printed on it." />
          </Grid>
        </Grid>

        <Box id="programmes" sx={{ scrollMarginTop: 80 }}>
          <Typography variant="h4" component="h2">Programmes</Typography>
          <Typography color="text.secondary" sx={{ mb: 2 }}>
            {total} programmes in {catalogue?.faculties.length ?? 0} faculties and schools.
          </Typography>
          <Stack direction={{ xs: "column", md: "row" }} spacing={2} sx={{ mb: 3 }} alignItems={{ md: "center" }}>
            <TextField placeholder="Search programmes" value={query} onChange={(e) => setQuery(e.target.value)} sx={{ maxWidth: 360 }}
              slotProps={{ input: { startAdornment: <InputAdornment position="start"><SearchIcon fontSize="small" /></InputAdornment> } }} />
            <Stack direction="row" sx={{ flexWrap: "wrap", gap: 1 }}>
              <Chip label="All levels" color={level ? "default" : "primary"} onClick={() => setLevel(null)} />
              {levels.map((l) => <Chip key={l} label={l} color={level === l ? "primary" : "default"} onClick={() => setLevel(l)} />)}
            </Stack>
          </Stack>
          {faculties.length === 0 && <Typography color="text.secondary">No programme matches.</Typography>}
          <Stack spacing={3}>
            {faculties.map((f) => (
              <Card key={f.code}>
                <CardContent>
                  <Typography variant="h6" sx={{ mb: 1.5 }}>{f.name}</Typography>
                  <Grid container spacing={1}>
                    {f.programmes.map((p) => (
                      <Grid key={p.code} size={{ xs: 12, sm: 6, lg: 4 }}>
                        <Box sx={{ p: 1.5, borderRadius: 2, bgcolor: "background.default", height: "100%" }}>
                          <Typography fontWeight={600} sx={{ fontSize: "0.95rem" }}>{p.name}</Typography>
                          <Typography variant="caption" color="text.secondary">
                            {p.level} · {years(p.terms, termsPerYear)} · {p.code}
                          </Typography>
                        </Box>
                      </Grid>
                    ))}
                  </Grid>
                </CardContent>
              </Card>
            ))}
          </Stack>
        </Box>
      </Container>

      <Box component="footer" sx={{ borderTop: 1, borderColor: "divider", py: 3 }}>
        <Container maxWidth="lg">
          <Typography variant="body2" color="text.secondary">
            {site?.name} · Powered by {site?.product ?? "University SIS"}
            {site?.mode === "onprem" ? " · run by the university on its own server" : " · hosted service"}
          </Typography>
        </Container>
      </Box>
    </Box>
  );
}
