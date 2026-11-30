/** Set-up: the routine steps the system does by itself, and what it did. */
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import ErrorIcon from "@mui/icons-material/Error";
import { Alert, Card, CardContent, List, ListItem, ListItemIcon, ListItemText, Stack, Switch, Typography } from "@mui/material";
import { errorText, useAutomationLogsQuery, useRulesQuery, useToggleRuleMutation } from "../api/api";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { humanise, when } from "../lib/format";

export default function AutomationPage() {
  const toast = useToast();
  const rules = useRulesQuery();
  const logs = useAutomationLogsQuery();
  const [toggle] = useToggleRuleMutation();

  return (
    <Page title="Automation" subtitle="Official, routine steps happen by themselves. Personal choices stay with the student.">
      <Alert severity="info" sx={{ mb: 3 }}>
        When something happens (for example a student is admitted) the rules below run. A rule that fails never blocks the event; it appears in the log so staff can act.
      </Alert>
      <Typography variant="h6" sx={{ mb: 1 }}>Rules</Typography>
      <Async loading={rules.isLoading} error={rules.error}>
        <Stack spacing={1.5} sx={{ mb: 4 }}>
          {(rules.data ?? []).map((r) => (
            <Card key={r.id}><CardContent sx={{ display: "flex", alignItems: "center", gap: 2 }}>
              <Stack sx={{ flex: 1 }}>
                <Typography fontWeight={600}>{r.name}</Typography>
                <Typography variant="body2" color="text.secondary">When: {humanise(r.trigger)} → {humanise(r.action)}</Typography>
              </Stack>
              <Switch checked={r.is_enabled} onChange={async (e) => {
                const res = await toggle({ id: r.id, is_enabled: e.target.checked });
                if ("error" in res) toast.show(errorText(res.error), "error");
              }} />
            </CardContent></Card>
          ))}
        </Stack>
      </Async>
      <Typography variant="h6" sx={{ mb: 1 }}>Recent activity</Typography>
      <Async loading={logs.isLoading} error={logs.error}>
        {logs.data?.length ? (
          <Card><List disablePadding>
            {logs.data.slice(0, 30).map((l) => (
              <ListItem key={l.id} divider>
                <ListItemIcon>{l.ok ? <CheckCircleIcon color="success" /> : <ErrorIcon color="error" />}</ListItemIcon>
                <ListItemText primary={l.message || humanise(l.trigger)} secondary={`${humanise(l.trigger)} · ${when(l.created_at)}`} />
              </ListItem>
            ))}
          </List></Card>
        ) : <Empty text="Nothing has run yet." />}
      </Async>
    </Page>
  );
}
