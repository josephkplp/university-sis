/** Approvals: what is waiting for me, and the progress of my own requests. */
import { Box, Button, Card, CardContent, Chip, Dialog, DialogActions, DialogContent, DialogTitle, Stack, Step, StepLabel, Stepper, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { errorText, useDecideMutation, useInboxQuery, useMyRequestsQuery } from "../api/api";
import type { ApprovalRequest } from "../api/types";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { when } from "../lib/format";

function Progress({ r }: { r: ApprovalRequest }) {
  return (
    <Stepper activeStep={r.status === "approved" ? r.steps.length : r.current_step} alternativeLabel sx={{ my: 2 }}>
      {r.steps.map((s) => <Step key={s.order}><StepLabel>{s.label}</StepLabel></Step>)}
    </Stepper>
  );
}

export default function ApprovalsPage() {
  const toast = useToast();
  const inbox = useInboxQuery();
  const mine = useMyRequestsQuery();
  const [decide, { isLoading }] = useDecideMutation();
  const [target, setTarget] = useState<{ r: ApprovalRequest; verb: "approve" | "reject" } | null>(null);
  const [note, setNote] = useState("");

  const confirm = async () => {
    if (!target) return;
    const res = await decide({ id: target.r.id, verb: target.verb, note });
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show(target.verb === "approve" ? "Approved." : "Rejected.");
    setTarget(null);
    setNote("");
  };

  return (
    <Page title="Approvals" subtitle="Each university decides who must approve what. These are the steps waiting for you.">
      <Typography variant="h6" sx={{ mb: 1 }}>Waiting for you</Typography>
      <Async loading={inbox.isLoading} error={inbox.error}>
        {inbox.data?.length ? (
          <Stack spacing={2} sx={{ mb: 4 }}>
            {inbox.data.map((r) => (
              <Card key={r.id}><CardContent>
                <Typography fontWeight={600}>{r.summary}</Typography>
                <Typography variant="body2" color="text.secondary">Requested by {r.requested_by_name} · {when(r.created_at)}</Typography>
                <Progress r={r} />
                <Stack direction="row" spacing={1}>
                  <Button variant="contained" onClick={() => setTarget({ r, verb: "approve" })}>Approve</Button>
                  <Button color="error" onClick={() => setTarget({ r, verb: "reject" })}>Reject</Button>
                </Stack>
              </CardContent></Card>
            ))}
          </Stack>
        ) : <Box sx={{ mb: 4 }}><Empty text="Nothing is waiting for you." /></Box>}
      </Async>

      <Typography variant="h6" sx={{ mb: 1 }}>Requests I made</Typography>
      <Async loading={mine.isLoading} error={mine.error}>
        {mine.data?.length ? (
          <Stack spacing={1.5}>
            {mine.data.map((r) => (
              <Card key={r.id}><CardContent>
                <Stack direction="row" justifyContent="space-between" spacing={1}>
                  <Typography fontWeight={600}>{r.summary}</Typography>
                  <Chip size="small" label={r.status} color={r.status === "approved" ? "success" : r.status === "rejected" ? "error" : "default"} />
                </Stack>
                {r.decisions.map((d, i) => (
                  <Typography key={i} variant="body2" color="text.secondary">
                    {d.approved ? "Approved" : "Rejected"} by {d.decided_by_name}{d.note ? `: ${d.note}` : ""}
                  </Typography>
                ))}
              </CardContent></Card>
            ))}
          </Stack>
        ) : <Empty text="You have not made any requests." />}
      </Async>

      <Dialog open={!!target} onClose={() => setTarget(null)} fullWidth maxWidth="xs">
        <DialogTitle>{target?.verb === "approve" ? "Approve this request?" : "Reject this request?"}</DialogTitle>
        <DialogContent>
          <Typography sx={{ mb: 2 }}>{target?.r.summary}</Typography>
          <TextField label={target?.verb === "reject" ? "Reason (the requester will see it)" : "Note (optional)"} multiline minRows={2} value={note} onChange={(e) => setNote(e.target.value)} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setTarget(null)}>Cancel</Button>
          <Button variant="contained" disabled={isLoading} onClick={confirm}>Confirm</Button>
        </DialogActions>
      </Dialog>
    </Page>
  );
}
