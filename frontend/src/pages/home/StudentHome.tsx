/** Student home: a personal, mobile-first dashboard (progress, fees, work due, clearance, quick actions), unlike the staff home. */
import AssignmentIcon from "@mui/icons-material/AssignmentOutlined";
import DescriptionIcon from "@mui/icons-material/DescriptionOutlined";
import GradeIcon from "@mui/icons-material/GradeOutlined";
import PaymentsIcon from "@mui/icons-material/PaymentsOutlined";
import SchoolIcon from "@mui/icons-material/SchoolOutlined";
import SupportAgentIcon from "@mui/icons-material/SupportAgentOutlined";
import { Alert, Box, Button, Card, CardActionArea, CardContent, Chip, LinearProgress, List, ListItem, ListItemText, Stack, Typography } from "@mui/material";
import { Link as RouterLink } from "react-router-dom";
import { useMyOfferQuery, useMyClearanceQuery, useMyInvoicesQuery, useMyRegistrationsQuery, useMyWorkQuery, useNoticesQuery, useSemestersQuery, useTranscriptQuery } from "../../api/api";
import type { Profile } from "../../api/types";
import { Empty } from "../../components/Page";
import { ugx, when } from "../../lib/format";
import { pageOn } from "../../lib/permissions";

const ACTIONS = [
  { to: "/progress", label: "My progress", icon: <SchoolIcon /> },
  { to: "/courses", label: "Courses", icon: <AssignmentIcon /> },
  { to: "/results", label: "Results", icon: <GradeIcon /> },
  { to: "/fees", label: "Pay fees", icon: <PaymentsIcon /> },
  { to: "/documents", label: "Documents", icon: <DescriptionIcon /> },
  { to: "/help", label: "Help desk", icon: <SupportAgentIcon /> },
];

const visible = (p: Profile) => ACTIONS.filter((a) => pageOn(p, a.to));

export default function StudentHome({ profile }: { profile: Profile }) {
  const { data: notices } = useNoticesQuery();
  const { data: invoices } = useMyInvoicesQuery();
  const { data: regs } = useMyRegistrationsQuery();
  const { data: semesters } = useSemestersQuery();
  const current = semesters?.find((s) => s.is_current);
  const { data: work } = useMyWorkQuery();
  const { data: transcript } = useTranscriptQuery();
  const { data: clearance } = useMyClearanceQuery();
  const { data: offer } = useMyOfferQuery();

  const owing = invoices?.reduce((sum, i) => sum + Number(i.balance), 0) ?? 0;
  const registered = regs?.filter((r) => r.status === "registered" && r.semester === current?.id) ?? [];
  const due = (work ?? [])
    .flatMap((b) => b.assignments.filter((a) => !a.my_submission).map((a) => ({ ...a, course: b.course_code })))
    .sort((a, b) => (a.due_at ?? "9").localeCompare(b.due_at ?? "9"))
    .slice(0, 4);
  const required = clearance?.eligibility.required_credits ?? 0;
  const earned = transcript?.credits_earned ?? 0;
  const pct = required ? Math.min(100, Math.round((earned / required) * 100)) : 0;
  const cleared = clearance?.clearance.items.filter((i) => i.cleared).length ?? 0;
  const items = clearance?.clearance.items.length ?? 0;

  return (
    <Box>
      <Box sx={{ bgcolor: "primary.main", color: "primary.contrastText", borderRadius: 3, p: { xs: 2.5, sm: 3.5 }, mb: 2.5 }}>
        <Typography variant="body2" sx={{ opacity: 0.75 }}>{profile.university}</Typography>
        <Typography variant="h5" sx={{ fontWeight: 700, mb: 2 }}>Hello, {profile.full_name.split(" ")[0] || "there"}</Typography>
        <Stack direction="row" spacing={3} useFlexGap flexWrap="wrap">
          <Box><Typography variant="caption" sx={{ opacity: 0.75 }}>CGPA</Typography><Typography variant="h4" sx={{ color: "#e3c47a" }}>{transcript?.cgpa ?? "–"}</Typography></Box>
          <Box><Typography variant="caption" sx={{ opacity: 0.75 }}>Credits earned</Typography><Typography variant="h4">{earned}</Typography></Box>
          <Box><Typography variant="caption" sx={{ opacity: 0.75 }}>Courses this term</Typography><Typography variant="h4">{registered.length}</Typography></Box>
        </Stack>
        {required > 0 && (
          <Box sx={{ mt: 2 }}>
            <Typography variant="caption" sx={{ opacity: 0.75 }}>Progress to graduation: {earned} of {required} credits</Typography>
            <LinearProgress variant="determinate" value={pct} sx={{ mt: 0.5, height: 8, borderRadius: 4, bgcolor: "rgba(255,255,255,.2)", "& .MuiLinearProgress-bar": { bgcolor: "#e3c47a" } }} />
          </Box>
        )}
      </Box>

      {offer?.status && offer.status.stage === "provisional" && (
        <Alert severity="info" sx={{ mb: 2.5 }} action={<Button color="inherit" component={RouterLink} to="/offer">Open</Button>}>
          {offer.status.accepted_at ? "Your admission is provisional. Complete the remaining conditions." : "Your admission is provisional. Accept your offer to continue."}
        </Alert>
      )}

      {owing > 0 && (
        <Alert severity="warning" sx={{ mb: 2.5 }} action={<Button color="inherit" component={RouterLink} to="/fees">Pay</Button>}>
          You owe {ugx(owing)}. Generate a PRN and pay from your phone.
        </Alert>
      )}

      <Box sx={{ display: "grid", gridTemplateColumns: { xs: "repeat(3, 1fr)", sm: "repeat(6, 1fr)" }, gap: 1.5, mb: 3 }}>
        {visible(profile).map((a) => (
          <Card key={a.to}><CardActionArea component={RouterLink} to={a.to} sx={{ py: 1.5, textAlign: "center" }}>
            <Box sx={{ color: "secondary.main" }}>{a.icon}</Box>
            <Typography variant="caption" sx={{ fontWeight: 600 }}>{a.label}</Typography>
          </CardActionArea></Card>
        ))}
      </Box>

      <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", md: "1fr 1fr" }, gap: 2, mb: 3 }}>
        <Card><CardContent>
          <Typography variant="h6" sx={{ mb: 1 }}>Work to hand in</Typography>
          {due.length ? due.map((a) => (
            <Box key={a.id} sx={{ mb: 1 }}>
              <Typography sx={{ fontWeight: 600 }}>{a.title}</Typography>
              <Typography variant="body2" color="text.secondary">{a.course}{a.due_at ? ` · due ${when(a.due_at)}` : ""}</Typography>
            </Box>
          )) : <Typography variant="body2" color="text.secondary">Nothing waiting. Well done.</Typography>}
          <Button component={RouterLink} to="/learn" size="small" sx={{ mt: 1 }}>Open my learning</Button>
        </CardContent></Card>
        <Card><CardContent>
          <Typography variant="h6" sx={{ mb: 1 }}>Graduation clearance</Typography>
          <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1 }}>
            <Chip size="small" color={items && cleared === items ? "success" : "warning"} label={`${cleared} of ${items} cleared`} />
            {clearance?.eligibility.eligible && <Chip size="small" variant="outlined" label="meets graduation rules" />}
          </Stack>
          <Typography variant="body2" color="text.secondary">Need proof of your results for an employer? Get a statement they can verify online.</Typography>
          <Button component={RouterLink} to="/documents" size="small" sx={{ mt: 1 }}>Documents</Button>
        </CardContent></Card>
      </Box>

      <Typography variant="h6" sx={{ mb: 1 }}>Updates for you</Typography>
      {notices && notices.length > 0 ? (
        <Card><List disablePadding>
          {notices.slice(0, 5).map((n) => (
            <ListItem key={n.id} divider>
              <ListItemText primary={n.title} secondary={<Box component="span">{n.body}<br />{when(n.created_at)}</Box>} />
            </ListItem>
          ))}
        </List></Card>
      ) : <Empty text="Nothing new. Updates about your requests and fees appear here." />}
    </Box>
  );
}
