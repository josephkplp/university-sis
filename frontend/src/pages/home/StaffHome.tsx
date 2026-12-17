/**
 * Staff home: one dashboard per kind of work. The role someone holds (administrator, registrar, finance,
 * admissions, lecturer) picks the headline numbers and the shortcuts, so each person sees their own desk.
 */
import { Box, Button, Card, CardActionArea, CardContent, Chip, List, ListItem, ListItemText, Stack, Typography, Alert } from "@mui/material";
import { Link as RouterLink } from "react-router-dom";
import { useApplicationsQuery, useCoordinationQueueQuery, useDocDeskQuery, useInboxQuery, useMyTeachingQuery, useNoticesQuery, useSemestersQuery, useStudentsQuery, useTicketQueueQuery } from "../../api/api";
import type { Profile } from "../../api/types";
import { Empty } from "../../components/Page";
import { when } from "../../lib/format";
import { can, canAny, pageOn } from "../../lib/permissions";

type Kind = "admin" | "registrar" | "finance" | "admissions" | "coordinator" | "lecturer" | "staff";

/** Pick the dashboard that fits what this person can do, most specific first. */
export function kindOf(p: Profile): Kind {
  if (can(p, "settings.manage")) return "admin";
  if (canAny(p, "documents.manage", "clearance.manage", "grading.manage")) return "registrar";
  if (canAny(p, "payments.record", "fees.view")) return "finance";
  if (can(p, "admissions.manage")) return "admissions";
  if (can(p, "registration.coordinate")) return "coordinator";
  if (canAny(p, "marks.enter", "marks.override")) return "lecturer";
  return "staff";
}

const COPY: Record<Kind, { title: string; line: string }> = {
  admin: { title: "University control room", line: "Set up the rules, people and structure, and keep the university running." },
  registrar: { title: "Registry desk", line: "Documents, clearance, grading and student records." },
  finance: { title: "Finance desk", line: "Fees, PRN payments and partner channels." },
  admissions: { title: "Admissions desk", line: "Applications waiting for a decision." },
  coordinator: { title: "Coordination", line: "Courses for your students this term, and their requests to register or drop." },
  lecturer: { title: "My teaching", line: "Your courses, coursework to mark and marks to enter." },
  staff: { title: "My work", line: "What is waiting for you." },
};

export default function StaffHome({ profile }: { profile: Profile }) {
  const kind = kindOf(profile);
  const { data: notices } = useNoticesQuery();
  const { data: inbox } = useInboxQuery(undefined, { skip: !can(profile, "approvals.act") });
  const teaches = kind === "lecturer" || kind === "coordinator";
  const { data: semesters } = useSemestersQuery(undefined, { skip: !teaches });
  const current = semesters?.find((s) => s.is_current);
  const { data: offerings } = useMyTeachingQuery(current?.id, { skip: !teaches || !current });
  const { data: desk } = useDocDeskQuery(undefined, { skip: kind !== "registrar" });
  const { data: students } = useStudentsQuery(undefined, { skip: !can(profile, "students.view") || !["admin", "registrar"].includes(kind) });
  const { data: tickets } = useTicketQueueQuery(undefined, { skip: !can(profile, "tickets.handle") });
  const { data: apps } = useApplicationsQuery(undefined, { skip: kind !== "admissions" });

  const { data: queue } = useCoordinationQueueQuery(undefined, { skip: kind !== "coordinator" });
  const waiting = inbox?.length ?? 0;
  const stats: { label: string; value: number | string; to?: string }[] = [];
  if (can(profile, "approvals.act")) stats.push({ label: "Waiting for your approval", value: waiting, to: "/approvals" });
  if (kind === "coordinator") stats.push({ label: "Requests waiting for you", value: queue?.filter((r) => r.status === "requested" || r.drop_requested).length ?? 0, to: "/coordination" });
  if (kind === "lecturer" || kind === "coordinator") stats.push({ label: "Courses I teach this term", value: offerings?.length ?? 0, to: "/teaching" });
  if (kind === "registrar") stats.push({ label: "Open document requests", value: (desk ?? []).filter((r) => !["completed", "rejected", "cancelled"].includes(r.status)).length, to: "/desk" });
  if (kind === "admin" || kind === "registrar") stats.push({ label: "Students", value: students?.length ?? 0, to: "/students" });
  if (can(profile, "tickets.handle")) stats.push({ label: "Open student tickets", value: (tickets ?? []).filter((t) => t.status !== "closed").length, to: "/tickets" });
  if (kind === "admissions") stats.push({ label: "Applications to decide", value: (apps ?? []).filter((a) => a.status === "submitted").length, to: "/admissions" });

  const actions: Record<Kind, { to: string; label: string }[]> = {
    admin: [{ to: "/modules", label: "Modules" }, { to: "/setup", label: "Setup wizard" }, { to: "/settings", label: "University rules" }, { to: "/people", label: "People" }, { to: "/roles", label: "Roles" }, { to: "/structure", label: "Structure" }, { to: "/flows", label: "Approval chains" }],
    registrar: [{ to: "/desk", label: "Document desk" }, { to: "/students", label: "Students" }, { to: "/grading", label: "Grading" }, { to: "/approvals", label: "Approvals" }, { to: "/tickets", label: "Tickets" }],
    finance: [{ to: "/payments", label: "Fees & payments" }, { to: "/channels", label: "Payment channels" }, { to: "/approvals", label: "Approvals" }],
    admissions: [{ to: "/admissions", label: "Applications" }, { to: "/students", label: "Students" }, { to: "/approvals", label: "Approvals" }],
    coordinator: [{ to: "/coordination", label: "Assign courses & requests" }, { to: "/marks", label: "Enter marks" }, { to: "/teaching", label: "Teaching & coursework" }, { to: "/profile", label: "My profile" }],
    lecturer: [{ to: "/marks", label: "Enter marks" }, { to: "/teaching", label: "Teaching & coursework" }, { to: "/approvals", label: "Approvals" }, { to: "/profile", label: "My profile" }],
    staff: [{ to: "/approvals", label: "Approvals" }, { to: "/profile", label: "My profile" }],
  };
  const shortcuts = actions[kind].filter((a) => canAccess(profile, a.to) && pageOn(profile, a.to));

  return (
    <Box>
      <Box sx={{ bgcolor: "primary.main", color: "primary.contrastText", borderRadius: 3, p: { xs: 2.5, sm: 3.5 }, mb: 2.5 }}>
        <Typography variant="body2" sx={{ opacity: 0.75 }}>{profile.university}</Typography>
        <Typography variant="h5" sx={{ fontWeight: 700 }}>{COPY[kind].title}</Typography>
        <Typography sx={{ opacity: 0.85, mb: 1.5 }}>Hello, {profile.full_name.split(" ")[0] || "there"}. {COPY[kind].line}</Typography>
        <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap">
          {profile.assignments.map((a) => (
            <Chip key={a.id} size="small" variant="outlined" sx={{ color: "#e3c47a", borderColor: "#e3c47a" }} label={`${a.title || a.role_name}${a.unit_name ? ` · ${a.unit_name}` : ""}`} />
          ))}
        </Stack>
      </Box>

      {kind === "admin" && profile.setup_complete === false && (
        <Alert severity="warning" sx={{ mb: 2.5 }} action={<Button color="inherit" component={RouterLink} to="/setup">Continue setup</Button>}>
          Your university's setup is not finished yet. A few questions decide how the system works for everyone.
        </Alert>
      )}

      {stats.length > 0 && (
        <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr 1fr", md: "repeat(4, 1fr)" }, gap: 1.5, mb: 3 }}>
          {stats.map((s) => (
            <Card key={s.label}><CardActionArea component={RouterLink} to={s.to ?? "/"}><CardContent>
              <Typography variant="body2" color="text.secondary">{s.label}</Typography>
              <Typography variant="h4">{s.value}</Typography>
            </CardContent></CardActionArea></Card>
          ))}
        </Box>
      )}

      <Typography variant="h6" sx={{ mb: 1 }}>Your shortcuts</Typography>
      <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap" sx={{ mb: 3 }}>
        {shortcuts.map((a) => <Button key={a.to} variant="outlined" component={RouterLink} to={a.to}>{a.label}</Button>)}
      </Stack>

      <Typography variant="h6" sx={{ mb: 1 }}>Notifications</Typography>
      {notices && notices.length > 0 ? (
        <Card><List disablePadding>
          {notices.slice(0, 6).map((n) => (
            <ListItem key={n.id} divider>
              <ListItemText primary={n.title} secondary={<Box component="span">{n.body}<br />{when(n.created_at)}</Box>} />
            </ListItem>
          ))}
        </List></Card>
      ) : <Empty text="Nothing new. Updates about requests and approvals appear here." />}
    </Box>
  );
}

/** Keep a shortcut only when the person holds the permission for that page. */
function canAccess(p: Profile, to: string) {
  const need: Record<string, string[]> = {
    "/setup": ["settings.manage"], "/settings": ["settings.manage"], "/people": ["users.manage"], "/roles": ["roles.manage"],
    "/structure": ["structure.manage"], "/flows": ["settings.manage"], "/desk": ["documents.manage", "clearance.manage"],
    "/students": ["students.view"], "/grading": ["grading.manage"], "/approvals": ["approvals.act"], "/tickets": ["tickets.handle"],
    "/payments": ["payments.record", "fees.view"], "/channels": ["channels.manage"], "/admissions": ["admissions.manage"],
    "/marks": ["marks.enter", "marks.override"], "/modules": ["settings.manage"], "/coordination": ["registration.coordinate"], "/teaching": ["marks.enter", "marks.override"],
  };
  return !need[to] || canAny(p, ...need[to]);
}
