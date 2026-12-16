/** Home: a short summary that depends on who is signed in. */
import { Alert, Box, Button, Card, CardContent, Chip, List, ListItem, ListItemText, Stack, Typography } from "@mui/material";
import { Link as RouterLink } from "react-router-dom";
import { useInboxQuery, useMyInvoicesQuery, useMyRegistrationsQuery, useNoticesQuery } from "../api/api";
import type { Profile } from "../api/types";
import { Empty, Page } from "../components/Page";
import { ugx, when } from "../lib/format";
import { can } from "../lib/permissions";

function Stat({ label, value, to }: { label: string; value: string | number; to?: string }) {
  return (
    <Card sx={{ flex: 1, minWidth: 150 }}>
      <CardContent>
        <Typography variant="body2" color="text.secondary">{label}</Typography>
        <Typography variant="h4" sx={{ my: 0.5 }}>{value}</Typography>
        {to && <Button component={RouterLink} to={to} size="small">Open</Button>}
      </CardContent>
    </Card>
  );
}

export default function HomePage({ profile }: { profile: Profile }) {
  const { data: notices } = useNoticesQuery();
  const { data: inbox } = useInboxQuery(undefined, { skip: !can(profile, "approvals.act") });
  const { data: invoices } = useMyInvoicesQuery(undefined, { skip: !profile.is_student });
  const { data: regs } = useMyRegistrationsQuery(undefined, { skip: !profile.is_student });
  const owing = invoices?.reduce((sum, i) => sum + Number(i.balance), 0) ?? 0;

  return (
    <Page title={`Welcome, ${profile.full_name.split(" ")[0] || "there"}`} subtitle={profile.university}>
      <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap" sx={{ mb: 3 }}>
        {profile.assignments.map((a) => (
          <Chip key={a.id} color="primary" variant="outlined" label={`${a.title || a.role_name}${a.unit_name ? ` · ${a.unit_name}` : ""}`} />
        ))}
        {profile.is_student && <Chip color="secondary" variant="outlined" label="Student" />}
      </Stack>

      {can(profile, "settings.manage") && profile.setup_complete === false && (
        <Alert severity="warning" sx={{ mb: 3 }}
          action={<Button color="inherit" component={RouterLink} to="/setup">Continue setup</Button>}>
          Your university's setup is not finished yet. A few questions decide how the system works for you.
        </Alert>
      )}

      <Stack direction={{ xs: "column", sm: "row" }} spacing={2} sx={{ mb: 4 }}>
        {profile.is_student && <Stat label="Courses registered" value={regs?.filter((r) => r.status === "registered").length ?? 0} to="/courses" />}
        {profile.is_student && <Stat label="Fees outstanding" value={ugx(owing)} to="/fees" />}
        {can(profile, "approvals.act") && <Stat label="Waiting for your approval" value={inbox?.length ?? 0} to="/approvals" />}
      </Stack>

      <Typography variant="h6" sx={{ mb: 1 }}>Notifications</Typography>
      {notices && notices.length > 0 ? (
        <Card><List disablePadding>
          {notices.slice(0, 8).map((n) => (
            <ListItem key={n.id} divider>
              <ListItemText primary={n.title} secondary={<Box component="span">{n.body}<br />{when(n.created_at)}</Box>} />
            </ListItem>
          ))}
        </List></Card>
      ) : <Empty text="Nothing new. Updates about your requests and fees appear here." />}
    </Page>
  );
}
