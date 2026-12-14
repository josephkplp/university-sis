/** Student: open a help-desk ticket and follow the conversation; staff: the office queue with deadlines. */
import { Alert, Box, Button, Card, CardContent, Chip, MenuItem, Stack, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { errorText, useMyTicketsQuery, useOpenTicketMutation, useStaffReplyMutation, useStudentReplyMutation, useTicketQueueQuery } from "../api/api";
import type { TicketItem } from "../api/types";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { when } from "../lib/format";

const CATEGORIES = [
  ["documents", "Certificates and transcripts"], ["fees", "Fees and payments"], ["results", "Results and marks"],
  ["registration", "Course registration"], ["other", "Something else"],
];

function Thread({ t, staff }: { t: TicketItem; staff: boolean }) {
  const toast = useToast();
  const [body, setBody] = useState("");
  const [studentReply] = useStudentReplyMutation();
  const [staffReply] = useStaffReplyMutation();
  const send = async (close = false) => {
    const res = staff ? await staffReply({ id: t.id, body, close }) : await studentReply({ id: t.id, body });
    if ("error" in res) return toast.show(errorText(res.error), "error");
    setBody("");
    toast.show("Sent.");
  };
  return (
    <Card><CardContent>
      <Stack direction="row" justifyContent="space-between" flexWrap="wrap" spacing={1}>
        <Typography sx={{ fontWeight: 600 }}>{t.subject}{staff && ` · ${t.student_name} (${t.student_number})`}</Typography>
        <Stack direction="row" spacing={1}>
          {t.overdue && <Chip size="small" color="error" label="Reply overdue" />}
          <Chip size="small" variant="outlined" label={t.status_label} />
        </Stack>
      </Stack>
      <Typography variant="caption" color="text.secondary">{t.category_label} · opened {when(t.created_at)} · {t.first_response_at ? "first reply sent" : `we aim to reply by ${when(t.respond_by)}`}</Typography>
      <Stack spacing={1} sx={{ my: 1.5 }}>
        {t.messages.map((m) => (
          <Box key={m.id} sx={{ p: 1.25, borderRadius: 2, bgcolor: m.from_staff ? "rgba(27,42,74,0.06)" : "background.default", border: 1, borderColor: "divider" }}>
            <Typography variant="caption" color="text.secondary">{staff ? (m.from_staff ? "Office" : "Student") : (m.from_staff ? "Office" : "You")} · {when(m.created_at)}</Typography>
            <Typography variant="body2" sx={{ whiteSpace: "pre-wrap" }}>{m.body}</Typography>
          </Box>
        ))}
      </Stack>
      {(t.status !== "closed" || !staff) && (
        <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
          <TextField label={staff ? "Reply" : "Add a message"} value={body} onChange={(e) => setBody(e.target.value)} multiline minRows={2} />
          <Stack spacing={1}>
            <Button variant="contained" disabled={!body.trim()} onClick={() => send(false)}>Send</Button>
            {staff && <Button disabled={!body.trim()} onClick={() => send(true)}>Send and close</Button>}
          </Stack>
        </Stack>
      )}
    </CardContent></Card>
  );
}

/** Student side. */
export function HelpPage() {
  const toast = useToast();
  const { data, isLoading, error } = useMyTicketsQuery();
  const [open, { isLoading: opening }] = useOpenTicketMutation();
  const [form, setForm] = useState({ category: "documents", subject: "", body: "" });
  const send = async () => {
    const res = await open(form);
    if ("error" in res) return toast.show(errorText(res.error), "error");
    setForm({ category: "documents", subject: "", body: "" });
    toast.show("Your ticket was opened. You will be notified when the office replies.");
  };
  return (
    <Page title="Help desk" subtitle="Ask the office anything. Every ticket has a deadline for the first reply, and you can see it.">
      <Card sx={{ mb: 3 }}><CardContent>
        <Stack spacing={2} sx={{ maxWidth: 620 }}>
          <TextField select label="About" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
            {CATEGORIES.map(([v, l]) => <MenuItem key={v} value={v}>{l}</MenuItem>)}
          </TextField>
          <TextField label="Subject" value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} />
          <TextField label="What is the problem?" multiline minRows={3} value={form.body} onChange={(e) => setForm({ ...form, body: e.target.value })} />
          <Button variant="contained" disabled={opening} onClick={send} sx={{ alignSelf: "flex-start" }}>Open ticket</Button>
        </Stack>
      </CardContent></Card>
      <Async loading={isLoading} error={error}>
        {data?.length ? <Stack spacing={2}>{data.map((t) => <Thread key={t.id} t={t} staff={false} />)}</Stack> : <Empty text="You have no tickets." />}
      </Async>
    </Page>
  );
}

/** Office side. */
export function TicketsPage() {
  const [filter, setFilter] = useState("open");
  const query = filter === "overdue" ? "overdue=1" : filter === "all" ? undefined : `status=${filter}`;
  const { data, isLoading, error } = useTicketQueueQuery(query);
  return (
    <Page title="Student tickets" subtitle="Oldest waiting first. Missed deadlines are flagged so nothing is ignored.">
      <TextField select label="Show" value={filter} onChange={(e) => setFilter(e.target.value)} sx={{ maxWidth: 240, mb: 3 }}>
        <MenuItem value="open">Waiting for the office</MenuItem><MenuItem value="overdue">Overdue</MenuItem>
        <MenuItem value="answered">Answered</MenuItem><MenuItem value="closed">Closed</MenuItem><MenuItem value="all">All</MenuItem>
      </TextField>
      <Async loading={isLoading} error={error}>
        {data?.length ? <Stack spacing={2}>{data.map((t) => <Thread key={t.id} t={t} staff />)}</Stack> : <Alert severity="success">Nothing here.</Alert>}
      </Async>
    </Page>
  );
}
