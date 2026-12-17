/** Lecturer: share resources, set assignments, and mark what students hand in. */
import DeleteOutlineIcon from "@mui/icons-material/DeleteOutline";
import { Box, Button, Card, CardContent, Chip, Dialog, DialogActions, DialogContent, DialogTitle, IconButton, Link, MenuItem, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography } from "@mui/material";
import { useState } from "react";
import {
  errorText, useAddAssignment2Mutation, useAddResourceMutation, useAssignmentsOfQuery, useDeleteResourceMutation,
  useMarkSubmissionMutation, useMyTeachingQuery, useOfferingsQuery, useResourcesQuery, useSemestersQuery, useSubmissionsOfQuery,
} from "../api/api";
import type { AssignmentItem, Profile } from "../api/types";
import { Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { when } from "../lib/format";
import { can } from "../lib/permissions";

function Submissions({ assignment, onClose }: { assignment: AssignmentItem; onClose: () => void }) {
  const toast = useToast();
  const { data } = useSubmissionsOfQuery(assignment.id);
  const [mark] = useMarkSubmissionMutation();
  const [edit, setEdit] = useState<Record<number, { score: string; feedback: string }>>({});
  const save = async (id: number) => {
    const d = edit[id];
    if (!d?.score) return toast.show("Enter a score.", "error");
    const res = await mark({ id, score: d.score, feedback: d.feedback ?? "" });
    toast.show("error" in res ? errorText(res.error) : "Marked. The student was notified.", "error" in res ? "error" : "success");
  };
  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="md">
      <DialogTitle>{assignment.title} · out of {assignment.max_score}</DialogTitle>
      <DialogContent>
        {data?.length ? (
          <Box sx={{ overflowX: "auto" }}>
            <Table size="small">
              <TableHead><TableRow><TableCell>Student</TableCell><TableCell>Work</TableCell><TableCell>Score</TableCell><TableCell>Feedback</TableCell><TableCell /></TableRow></TableHead>
              <TableBody>
                {data.map((s) => (
                  <TableRow key={s.id}>
                    <TableCell>{s.student_name}<br /><Typography variant="caption">{s.student_number}</Typography></TableCell>
                    <TableCell sx={{ maxWidth: 260 }}>
                      {s.text && <Typography variant="body2">{s.text}</Typography>}
                      {s.url && <Link href={s.url} target="_blank" rel="noopener noreferrer">Open link</Link>}
                      <Typography variant="caption" display="block">{when(s.submitted_at)} {s.is_late && <Chip size="small" color="warning" label="late" />}</Typography>
                    </TableCell>
                    <TableCell sx={{ width: 90 }}><TextField value={edit[s.id]?.score ?? s.score ?? ""} onChange={(e) => setEdit({ ...edit, [s.id]: { feedback: edit[s.id]?.feedback ?? s.feedback, score: e.target.value } })} inputMode="decimal" /></TableCell>
                    <TableCell><TextField value={edit[s.id]?.feedback ?? s.feedback} onChange={(e) => setEdit({ ...edit, [s.id]: { score: edit[s.id]?.score ?? String(s.score ?? ""), feedback: e.target.value } })} /></TableCell>
                    <TableCell><Button size="small" onClick={() => save(s.id)}>Save</Button></TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Box>
        ) : <Empty text="Nothing handed in yet." />}
      </DialogContent>
      <DialogActions><Button onClick={onClose}>Close</Button></DialogActions>
    </Dialog>
  );
}

export default function TeachingPage({ profile }: { profile: Profile }) {
  const toast = useToast();
  const { data: semesters } = useSemestersQuery();
  const current = semesters?.find((s) => s.is_current);
  // Lecturers see the courses they teach; whoever may override marks (e.g. the Registrar) sees every course.
  const everyCourse = can(profile, "marks.override");
  const allCourses = useOfferingsQuery(current?.id, { skip: !current || !everyCourse });
  const myCourses = useMyTeachingQuery(current?.id, { skip: !current || everyCourse });
  const offerings = everyCourse ? allCourses : myCourses;
  const [offering, setOffering] = useState<number | "">("");
  const resources = useResourcesQuery(offering as number, { skip: offering === "" });
  const assignments = useAssignmentsOfQuery(offering as number, { skip: offering === "" });
  const [addResource] = useAddResourceMutation();
  const [removeResource] = useDeleteResourceMutation();
  const [addAssignment] = useAddAssignment2Mutation();
  const [res, setRes] = useState({ title: "", url: "", kind: "notes" });
  const [asg, setAsg] = useState({ title: "", instructions: "", due: "", max: "10" });
  const [viewing, setViewing] = useState<AssignmentItem | null>(null);
  const report = (r: object, ok: string) => toast.show("error" in r ? errorText((r as { error: unknown }).error) : ok, "error" in r ? "error" : "success");

  return (
    <Page title="Teaching" subtitle="Share material with your class, set assignments and mark the work handed in.">
      <TextField select label="Course" value={offering} onChange={(e) => setOffering(Number(e.target.value))} sx={{ maxWidth: 420, mb: 3 }}>
        {(offerings.data ?? []).map((o) => <MenuItem key={o.id} value={o.id}>{o.course_code} · {o.course_title}</MenuItem>)}
      </TextField>
      {offering === "" ? <Empty text={offerings.data && offerings.data.length === 0 ? "You are not teaching any course this term." : "Choose a course."} /> : (
        <Stack spacing={3}>
          <Card><CardContent>
            <Typography variant="h6" sx={{ mb: 1 }}>Resources</Typography>
            <Stack spacing={0.5} sx={{ mb: 2 }}>
              {(resources.data ?? []).map((r) => (
                <Stack key={r.id} direction="row" alignItems="center" spacing={1}>
                  <Link href={r.url} target="_blank" rel="noopener noreferrer">{r.title}</Link><Chip size="small" variant="outlined" label={r.kind} />
                  <IconButton size="small" aria-label="Remove resource" onClick={async () => report(await removeResource(r.id), "Removed.")}><DeleteOutlineIcon fontSize="small" /></IconButton>
                </Stack>
              ))}
              {resources.data?.length === 0 && <Typography variant="body2" color="text.secondary">Nothing shared yet.</Typography>}
            </Stack>
            <Stack direction={{ xs: "column", md: "row" }} spacing={1.5}>
              <TextField label="Title" value={res.title} onChange={(e) => setRes({ ...res, title: e.target.value })} />
              <TextField label="Link (https://…)" value={res.url} onChange={(e) => setRes({ ...res, url: e.target.value })} />
              <TextField select label="Type" value={res.kind} onChange={(e) => setRes({ ...res, kind: e.target.value })} sx={{ minWidth: 130 }}>
                {["notes", "slides", "reading", "video", "other"].map((k) => <MenuItem key={k} value={k}>{k}</MenuItem>)}
              </TextField>
              <Button variant="contained" onClick={async () => { const r = await addResource({ offering, ...res }); report(r, "Shared with the class."); if (!("error" in r)) setRes({ title: "", url: "", kind: "notes" }); }}>Share</Button>
            </Stack>
          </CardContent></Card>

          <Card><CardContent>
            <Typography variant="h6" sx={{ mb: 1 }}>Assignments</Typography>
            <Stack spacing={1} sx={{ mb: 2 }}>
              {(assignments.data ?? []).map((a) => (
                <Stack key={a.id} direction="row" alignItems="center" spacing={1} flexWrap="wrap" useFlexGap>
                  <Typography sx={{ fontWeight: 600 }}>{a.title}</Typography>
                  <Typography variant="body2" color="text.secondary">{a.due_at ? `due ${when(a.due_at)}` : "no deadline"} · {a.submission_count} handed in</Typography>
                  <Button size="small" onClick={() => setViewing(a)}>Mark</Button>
                </Stack>
              ))}
              {assignments.data?.length === 0 && <Typography variant="body2" color="text.secondary">No assignments yet.</Typography>}
            </Stack>
            <Stack spacing={1.5}>
              <Stack direction={{ xs: "column", md: "row" }} spacing={1.5}>
                <TextField label="Title" value={asg.title} onChange={(e) => setAsg({ ...asg, title: e.target.value })} />
                <TextField label="Deadline" type="datetime-local" InputLabelProps={{ shrink: true }} value={asg.due} onChange={(e) => setAsg({ ...asg, due: e.target.value })} />
                <TextField label="Out of" value={asg.max} onChange={(e) => setAsg({ ...asg, max: e.target.value })} sx={{ maxWidth: 110 }} inputMode="decimal" />
              </Stack>
              <TextField label="Instructions" multiline minRows={2} value={asg.instructions} onChange={(e) => setAsg({ ...asg, instructions: e.target.value })} />
              <Button variant="contained" sx={{ alignSelf: "flex-start" }} onClick={async () => {
                const r = await addAssignment({ offering, title: asg.title, instructions: asg.instructions, max_score: asg.max, due_at: asg.due ? new Date(asg.due).toISOString() : null });
                report(r, "Assignment set."); if (!("error" in r)) setAsg({ title: "", instructions: "", due: "", max: "10" });
              }}>Set assignment</Button>
            </Stack>
          </CardContent></Card>
        </Stack>
      )}
      {viewing && <Submissions assignment={viewing} onClose={() => setViewing(null)} />}
    </Page>
  );
}
