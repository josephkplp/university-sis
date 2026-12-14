/** Registry: move document requests along, and clear students on clearance items. */
import { Alert, Box, Button, Card, CardContent, Chip, Dialog, DialogActions, DialogContent, DialogTitle, MenuItem, Stack, Switch, Tab, Tabs, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { errorText, useAdvanceDocMutation, useClearanceOfQuery, useDocDeskQuery, useSetClearanceMutation, useStudentsQuery } from "../api/api";
import type { DocRequest, Profile } from "../api/types";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { when } from "../lib/format";
import { can } from "../lib/permissions";

const NEXT: Record<string, { to: string; label: string }[]> = {
  approved: [{ to: "ready", label: "Mark ready" }, { to: "dispatched", label: "Dispatch by courier" }],
  ready: [{ to: "completed", label: "Handed over" }],
  dispatched: [{ to: "completed", label: "Delivered" }],
};

function Requests() {
  const toast = useToast();
  const { data, isLoading, error } = useDocDeskQuery();
  const [advance] = useAdvanceDocMutation();
  const [tracking, setTracking] = useState<{ row: DocRequest } | null>(null);
  const [ref, setRef] = useState("");

  const go = async (row: DocRequest, status: string, tracking_ref = "") => {
    const res = await advance({ id: row.id, status, tracking_ref });
    toast.show("error" in res ? errorText(res.error) : "Updated. The graduate was notified.", "error" in res ? "error" : "success");
    if (!("error" in res)) setTracking(null);
  };
  const active = (data ?? []).filter((r) => !["completed", "rejected", "cancelled"].includes(r.status));

  return (
    <Async loading={isLoading} error={error}>
      {active.length ? (
        <Stack spacing={2}>
          {active.map((r) => (
            <Card key={r.id}><CardContent>
              <Stack direction="row" justifyContent="space-between" flexWrap="wrap" spacing={1}>
                <Typography sx={{ fontWeight: 600 }}>{r.kind_label} · {r.student_name} ({r.student_number})</Typography>
                <Chip label={r.status_label} color={r.status === "submitted" ? "warning" : "primary"} variant="outlined" />
              </Stack>
              <Typography variant="body2" color="text.secondary">{r.delivery_label} · requested {when(r.created_at)}</Typography>
              {r.address && <Typography variant="body2">Deliver to: {r.address}</Typography>}
              {r.status === "submitted" && <Typography variant="body2" sx={{ mt: 1 }}>Waiting in <b>Approvals</b> for the approver to decide.</Typography>}
              <Stack direction="row" spacing={1} sx={{ mt: 1.5 }}>
                {(NEXT[r.status] ?? [])
                  .filter((n) => (n.to === "dispatched" ? r.delivery === "courier" : n.to !== "ready" || r.delivery !== "courier"))
                  .map((n) => (
                    <Button key={n.to} size="small" variant="outlined" onClick={() => (n.to === "dispatched" ? (setTracking({ row: r }), setRef("")) : go(r, n.to))}>{n.label}</Button>
                  ))}
              </Stack>
            </CardContent></Card>
          ))}
        </Stack>
      ) : <Empty text="No document requests are waiting." />}
      <Dialog open={!!tracking} onClose={() => setTracking(null)} fullWidth maxWidth="xs">
        <DialogTitle>Dispatch by courier</DialogTitle>
        <DialogContent>
          <Typography color="text.secondary" sx={{ mb: 2 }}>The graduate sees this reference and can follow the parcel.</Typography>
          <TextField label="Courier tracking reference" value={ref} onChange={(e) => setRef(e.target.value)} />
        </DialogContent>
        <DialogActions><Button onClick={() => setTracking(null)}>Cancel</Button><Button variant="contained" onClick={() => tracking && go(tracking.row, "dispatched", ref)}>Dispatch</Button></DialogActions>
      </Dialog>
    </Async>
  );
}

function Clearance() {
  const toast = useToast();
  const students = useStudentsQuery();
  const [student, setStudent] = useState<number | "">("");
  const info = useClearanceOfQuery(student as number, { skip: student === "" });
  const [setItem] = useSetClearanceMutation();
  const [notes, setNotes] = useState<Record<string, string>>({});

  const toggle = async (code: string, cleared: boolean) => {
    const res = await setItem({ student: student as number, item: code, cleared, note: notes[code] ?? "" });
    toast.show("error" in res ? errorText(res.error) : "Saved. The student was notified.", "error" in res ? "error" : "success");
  };

  return (
    <>
      <TextField select label="Student" value={student} onChange={(e) => setStudent(Number(e.target.value))} sx={{ maxWidth: 460, mb: 3 }}>
        {(students.data ?? []).map((s) => <MenuItem key={s.id} value={s.id}>{s.full_name} · {s.student_number}</MenuItem>)}
      </TextField>
      {student === "" ? <Empty text="Choose a student to see their clearance." /> : (
        <Async loading={info.isLoading} error={info.error}>
          {info.data && (
            <Card><CardContent>
              <Alert severity={info.data.eligibility.eligible ? "success" : "warning"} sx={{ mb: 2 }}>
                Credits {info.data.eligibility.earned_credits}/{info.data.eligibility.required_credits || "-"} · CGPA {info.data.eligibility.cgpa}
                {" "}· {info.data.eligibility.eligible ? "meets the graduation rules" : "does not meet the graduation rules"}
              </Alert>
              <Stack spacing={2}>
                {info.data.clearance.items.map((i) => (
                  <Stack key={i.code} direction={{ xs: "column", sm: "row" }} spacing={1.5} alignItems={{ sm: "center" }}>
                    <Box sx={{ flex: 1 }}>
                      <Typography sx={{ fontWeight: 600 }}>{i.name}</Typography>
                      <Typography variant="body2" color="text.secondary">{i.auto ? "Automatic: worked out from the student's invoices" : i.office ? `Cleared by the ${i.office}` : i.description}</Typography>
                    </Box>
                    {!i.auto && <TextField label="Note" value={notes[i.code] ?? i.note} onChange={(e) => setNotes({ ...notes, [i.code]: e.target.value })} sx={{ maxWidth: 260 }} />}
                    <Stack direction="row" alignItems="center">
                      <Switch checked={i.cleared} disabled={i.auto} onChange={(e) => toggle(i.code, e.target.checked)} />
                      <Typography variant="body2">{i.cleared ? "Cleared" : "Not cleared"}</Typography>
                    </Stack>
                  </Stack>
                ))}
              </Stack>
            </CardContent></Card>
          )}
        </Async>
      )}
    </>
  );
}

export default function DeskPage({ profile }: { profile: Profile }) {
  const showRequests = can(profile, "documents.manage");
  const showClearance = can(profile, "clearance.manage");
  const [tab, setTab] = useState(showRequests ? "requests" : "clearance");
  return (
    <Page title="Document desk" subtitle="Every graduate can see the status you set here, so keep it current.">
      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 3 }}>
        {showRequests && <Tab value="requests" label="Requests" />}
        {showClearance && <Tab value="clearance" label="Clearance" />}
      </Tabs>
      {tab === "requests" && showRequests && <Requests />}
      {tab === "clearance" && showClearance && <Clearance />}
    </Page>
  );
}
