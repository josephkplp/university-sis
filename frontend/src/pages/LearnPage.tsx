/** Student: course resources, assignments, hand-in and marks, grouped by course. */
import AssignmentIcon from "@mui/icons-material/AssignmentOutlined";
import LinkIcon from "@mui/icons-material/Link";
import { Box, Button, Card, CardContent, Chip, Dialog, DialogActions, DialogContent, DialogTitle, Divider, Link, Stack, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { errorText, useMyWorkQuery, useSubmitWorkMutation } from "../api/api";
import type { AssignmentItem } from "../api/types";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { when } from "../lib/format";

function Status({ a }: { a: AssignmentItem }) {
  const s = a.my_submission;
  if (!s) return <Chip size="small" label="Not handed in" />;
  if (s.score !== null) return <Chip size="small" color="success" label={`Marked: ${s.score} / ${a.max_score}`} />;
  return <Chip size="small" color="primary" variant="outlined" label={s.is_late ? "Handed in (late)" : "Handed in"} />;
}

export default function LearnPage() {
  const toast = useToast();
  const { data, isLoading, error } = useMyWorkQuery();
  const [submit, { isLoading: saving }] = useSubmitWorkMutation();
  const [target, setTarget] = useState<AssignmentItem | null>(null);
  const [form, setForm] = useState({ text: "", url: "" });

  const open = (a: AssignmentItem) => { setTarget(a); setForm({ text: a.my_submission?.text ?? "", url: a.my_submission?.url ?? "" }); };
  const send = async () => {
    if (!target) return;
    const res = await submit({ id: target.id, ...form });
    if ("error" in res) return toast.show(errorText(res.error), "error");
    toast.show("Your work was handed in.");
    setTarget(null);
  };

  return (
    <Page title="My learning" subtitle="Notes, readings and assignments from your lecturers, and your marks for them.">
      <Async loading={isLoading} error={error}>
        {data?.length ? (
          <Stack spacing={2}>
            {data.map((block) => (
              <Card key={block.offering}><CardContent>
                <Typography variant="h6">{block.course_code} · {block.course_title}</Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>{block.semester}</Typography>

                <Typography variant="subtitle2">Resources</Typography>
                {block.resources.length ? (
                  <Stack spacing={0.5} sx={{ mt: 0.5, mb: 2 }}>
                    {block.resources.map((r) => (
                      <Stack key={r.id} direction="row" spacing={1} alignItems="center">
                        <LinkIcon fontSize="small" color="secondary" />
                        <Link href={r.url} target="_blank" rel="noopener noreferrer" underline="hover">{r.title}</Link>
                        <Chip size="small" variant="outlined" label={r.kind} />
                      </Stack>
                    ))}
                  </Stack>
                ) : <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>Nothing shared yet.</Typography>}

                <Divider sx={{ mb: 1.5 }} />
                <Typography variant="subtitle2">Assignments</Typography>
                {block.assignments.length ? (
                  <Stack spacing={1.5} sx={{ mt: 1 }}>
                    {block.assignments.map((a) => (
                      <Box key={a.id} sx={{ p: 1.5, border: 1, borderColor: "divider", borderRadius: 2 }}>
                        <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
                          <AssignmentIcon fontSize="small" color="secondary" />
                          <Typography sx={{ fontWeight: 600 }}>{a.title}</Typography>
                          <Status a={a} />
                        </Stack>
                        <Typography variant="body2" color="text.secondary">{a.due_at ? `Due ${when(a.due_at)}` : "No deadline"} · out of {a.max_score}</Typography>
                        {a.instructions && <Typography variant="body2" sx={{ mt: 0.5 }}>{a.instructions}</Typography>}
                        {a.my_submission?.feedback && <Typography variant="body2" sx={{ mt: 0.5 }}><b>Feedback:</b> {a.my_submission.feedback}</Typography>}
                        {a.my_submission?.score == null && <Button size="small" sx={{ mt: 1 }} onClick={() => open(a)}>{a.my_submission ? "Change my work" : "Hand in"}</Button>}
                      </Box>
                    ))}
                  </Stack>
                ) : <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>No assignments yet.</Typography>}
              </CardContent></Card>
            ))}
          </Stack>
        ) : <Empty text="Register for courses to see their resources and assignments here." />}
      </Async>

      <Dialog open={!!target} onClose={() => setTarget(null)} fullWidth maxWidth="sm">
        <DialogTitle>{target?.title}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ pt: 1 }}>
            <TextField label="Your answer" multiline minRows={4} value={form.text} onChange={(e) => setForm({ ...form, text: e.target.value })} />
            <TextField label="Link to your work (optional)" value={form.url} onChange={(e) => setForm({ ...form, url: e.target.value })} helperText="For example a shared document or code repository." />
          </Stack>
        </DialogContent>
        <DialogActions><Button onClick={() => setTarget(null)}>Cancel</Button><Button variant="contained" disabled={saving} onClick={send}>Hand in</Button></DialogActions>
      </Dialog>
    </Page>
  );
}
