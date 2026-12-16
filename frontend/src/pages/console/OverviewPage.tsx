/** Platform Console home: how the installation is doing, and every university on it. */
import {
  Alert, Button, Card, CardContent, Chip, LinearProgress, Stack, Table, TableBody, TableCell, TableHead, TableRow,
  Typography,
} from "@mui/material";
import { Link as RouterLink } from "react-router-dom";
import { usePlatformOverviewQuery, usePlatformUniversitiesQuery } from "../../api/api";
import { Async, Empty, Page } from "../../components/Page";
import { PLAN_NAMES } from "./EnquiriesPage";

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <Card sx={{ flex: 1, minWidth: 150 }}><CardContent>
      <Typography variant="body2" color="text.secondary">{label}</Typography>
      <Typography variant="h5" sx={{ mt: 0.5 }}>{value}</Typography>
    </CardContent></Card>
  );
}

export default function OverviewPage() {
  const overview = usePlatformOverviewQuery();
  const universities = usePlatformUniversitiesQuery();
  const o = overview.data;
  return (
    <Page title="Universities" subtitle="Every university on this installation, its addresses and how far it has got with setup."
      actions={<Button variant="contained" component={RouterLink} to="/console/onboard">Onboard a university</Button>}>
      <Async loading={overview.isLoading} error={overview.error}>
        {o && (
          <>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2} sx={{ mb: 2 }}>
              <Stat label="Universities" value={o.universities} />
              <Stat label="Active / paused" value={`${o.active} / ${o.suspended}`} />
              <Stat label="Renewals due (30 days)" value={o.renewals_due} />
              <Stat label="New enquiries" value={o.new_enquiries} />
              <Stat label="Mode" value={o.mode === "onprem" ? "On-premise" : "Hosted"} />
              <Stat label="Database" value={o.database} />
            </Stack>
            {!o.cname_target && o.public_ips.length === 0 && (
              <Alert severity="info" sx={{ mb: 3 }}>
                Set <b>PLATFORM_CNAME_TARGET</b> (or <b>PLATFORM_PUBLIC_IPS</b>) on the server so the console can tell
                universities exactly which DNS record to add, and check it.
              </Alert>
            )}
          </>
        )}
      </Async>
      <Async loading={universities.isLoading} error={universities.error}>
        {universities.data?.length ? (
          <Card sx={{ overflowX: "auto" }}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>University</TableCell><TableCell>Addresses</TableCell><TableCell>Setup</TableCell>
                  <TableCell>People</TableCell><TableCell>Plan</TableCell><TableCell>Status</TableCell><TableCell />
                </TableRow>
              </TableHead>
              <TableBody>
                {universities.data.map((u) => (
                  <TableRow key={u.id} hover>
                    <TableCell>
                      <Typography fontWeight={600}>{u.name}</Typography>
                      <Typography variant="caption" color="text.secondary">{u.short_name} · {u.schema_name}</Typography>
                    </TableCell>
                    <TableCell>{u.domains.map((d) => <div key={d.id}>{d.domain}{d.is_primary && " ★"}</div>)}</TableCell>
                    <TableCell sx={{ minWidth: 140 }}>
                      {u.setup.complete ? <Chip size="small" color="success" label="Complete" /> : (
                        <>
                          <Typography variant="caption">{u.setup.done} of {u.setup.total} steps</Typography>
                          <LinearProgress variant="determinate" value={(100 * u.setup.done) / u.setup.total} />
                        </>
                      )}
                    </TableCell>
                    <TableCell>{u.people.users} users · {u.people.students} students</TableCell>
                    <TableCell>
                      {PLAN_NAMES[u.plan]}
                      <Typography variant="caption" display="block" color={u.paid_until && u.paid_until < new Date().toISOString().slice(0, 10) ? "error" : "text.secondary"}>
                        {u.paid_until ? `paid until ${u.paid_until}` : "no end date"}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Stack direction="row" spacing={0.5}>
                        <Chip size="small" color={u.is_active ? "primary" : "warning"} label={u.is_active ? "Active" : "Paused"} />
                        {u.is_example && <Chip size="small" variant="outlined" label="Example" />}
                      </Stack>
                    </TableCell>
                    <TableCell><Button size="small" component={RouterLink} to={`/console/universities/${u.id}`}>Manage</Button></TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Card>
        ) : <Empty text="No universities yet. Onboard the first one." />}
      </Async>
    </Page>
  );
}
