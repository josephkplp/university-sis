/** Registrar: the grading scale, degree classes, mark limits and CGPA rules of the university. */
import AddIcon from "@mui/icons-material/Add";
import DeleteOutlineIcon from "@mui/icons-material/DeleteOutline";
import { Box, Button, Card, CardContent, IconButton, MenuItem, Stack, Switch, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import {
  errorText, useDegreeClassesQuery, useGradeBandsQuery, useReplaceDegreeClassesMutation,
  useReplaceGradeBandsMutation, useSaveSettingsMutation, useSettingsQuery,
} from "../api/api";
import type { DegreeClass, GradeBand } from "../api/types";
import { Async, Page } from "../components/Page";
import { useToast } from "../components/Toast";

export default function GradingPage() {
  const toast = useToast();
  const bands = useGradeBandsQuery();
  const classes = useDegreeClassesQuery();
  const settings = useSettingsQuery();
  const [saveBands, { isLoading: savingBands }] = useReplaceGradeBandsMutation();
  const [saveClasses, { isLoading: savingClasses }] = useReplaceDegreeClassesMutation();
  const [saveSettings, { isLoading: savingRules }] = useSaveSettingsMutation();
  const [rows, setRows] = useState<GradeBand[]>([]);
  const [cls, setCls] = useState<DegreeClass[]>([]);
  const [rules, setRules] = useState({ cw: "40", ex: "60", policy: "latest", credits: "0", cgpa: "0" });

  useEffect(() => { if (bands.data) setRows(bands.data.map((b) => ({ ...b }))); }, [bands.data]);
  useEffect(() => { if (classes.data) setCls(classes.data.map((c) => ({ ...c }))); }, [classes.data]);
  useEffect(() => {
    const s = settings.data;
    if (s) setRules({
      cw: String(s["marks.coursework_max"].value), ex: String(s["marks.exam_max"].value),
      policy: String(s["grading.retake_policy"].value), credits: String(s["graduation.required_credits"].value),
      cgpa: String(s["graduation.min_cgpa"].value),
    });
  }, [settings.data]);

  const report = (res: object, ok: string) => toast.show("error" in res ? errorText((res as { error: unknown }).error) : ok, "error" in res ? "error" : "success");
  const setBand = (i: number, patch: Partial<GradeBand>) => setRows(rows.map((r, k) => (k === i ? { ...r, ...patch } : r)));

  return (
    <Page title="Grading" subtitle="You decide how marks become grades and degree classes. A new scale applies to marks entered afterwards; recorded grades never change by themselves.">
      <Async loading={bands.isLoading || classes.isLoading || settings.isLoading} error={bands.error ?? classes.error ?? settings.error}>
        <Card sx={{ mb: 3 }}><CardContent>
          <Typography variant="h6">1 · Grading scale</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>One band must start at 0, and points must not rise as the score falls.</Typography>
          <Box sx={{ overflowX: "auto" }}>
            <Table size="small">
              <TableHead><TableRow><TableCell>Grade</TableCell><TableCell>From score</TableCell><TableCell>Points</TableCell><TableCell>Pass</TableCell><TableCell /></TableRow></TableHead>
              <TableBody>
                {rows.map((r, i) => (
                  <TableRow key={i}>
                    <TableCell sx={{ width: 90 }}><TextField value={r.letter} onChange={(e) => setBand(i, { letter: e.target.value })} inputProps={{ maxLength: 3 }} /></TableCell>
                    <TableCell sx={{ width: 120 }}><TextField value={r.min_score} onChange={(e) => setBand(i, { min_score: e.target.value })} inputMode="decimal" /></TableCell>
                    <TableCell sx={{ width: 110 }}><TextField value={r.points} onChange={(e) => setBand(i, { points: e.target.value })} inputMode="decimal" /></TableCell>
                    <TableCell><Switch checked={r.is_pass} onChange={(e) => setBand(i, { is_pass: e.target.checked })} /></TableCell>
                    <TableCell><IconButton aria-label="Remove band" onClick={() => setRows(rows.filter((_, k) => k !== i))}><DeleteOutlineIcon /></IconButton></TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Box>
          <Stack direction="row" spacing={1} sx={{ mt: 2 }}>
            <Button startIcon={<AddIcon />} onClick={() => setRows([...rows, { letter: "", min_score: "", points: "", is_pass: true }])}>Add band</Button>
            <Button variant="contained" disabled={savingBands} onClick={async () => report(await saveBands(rows), "Grading scale saved.")}>Save scale</Button>
          </Stack>
        </CardContent></Card>

        <Card sx={{ mb: 3 }}><CardContent>
          <Typography variant="h6">2 · Degree classes</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>Shown on transcripts and certificates from the CGPA. Leave empty to print no classification.</Typography>
          <Stack spacing={1.5}>
            {cls.map((c, i) => (
              <Stack key={i} direction="row" spacing={1}>
                <TextField label="Class" value={c.name} onChange={(e) => setCls(cls.map((x, k) => (k === i ? { ...x, name: e.target.value } : x)))} />
                <TextField label="From CGPA" value={c.min_cgpa} sx={{ maxWidth: 140 }} inputMode="decimal" onChange={(e) => setCls(cls.map((x, k) => (k === i ? { ...x, min_cgpa: e.target.value } : x)))} />
                <IconButton aria-label="Remove class" onClick={() => setCls(cls.filter((_, k) => k !== i))}><DeleteOutlineIcon /></IconButton>
              </Stack>
            ))}
          </Stack>
          <Stack direction="row" spacing={1} sx={{ mt: 2 }}>
            <Button startIcon={<AddIcon />} onClick={() => setCls([...cls, { name: "", min_cgpa: "" }])}>Add class</Button>
            <Button variant="contained" disabled={savingClasses} onClick={async () => report(await saveClasses(cls), "Degree classes saved.")}>Save classes</Button>
          </Stack>
        </CardContent></Card>

        <Card><CardContent>
          <Typography variant="h6" sx={{ mb: 2 }}>3 · Marks, retakes and graduation</Typography>
          <Stack spacing={2} sx={{ maxWidth: 520 }}>
            <Stack direction="row" spacing={2}>
              <TextField label="Coursework out of" value={rules.cw} onChange={(e) => setRules({ ...rules, cw: e.target.value })} inputMode="numeric" />
              <TextField label="Exam out of" value={rules.ex} onChange={(e) => setRules({ ...rules, ex: e.target.value })} inputMode="numeric" />
            </Stack>
            <TextField select label="When a course is repeated, which attempt counts for the CGPA?" value={rules.policy} onChange={(e) => setRules({ ...rules, policy: e.target.value })}>
              <MenuItem value="latest">The latest attempt</MenuItem>
              <MenuItem value="best">The best attempt</MenuItem>
              <MenuItem value="all">Every attempt</MenuItem>
            </TextField>
            <Stack direction="row" spacing={2}>
              <TextField label="Credits needed to graduate (0 = not checked)" value={rules.credits} onChange={(e) => setRules({ ...rules, credits: e.target.value })} inputMode="numeric" />
              <TextField label="Minimum CGPA (0 = not checked)" value={rules.cgpa} onChange={(e) => setRules({ ...rules, cgpa: e.target.value })} inputMode="decimal" />
            </Stack>
            <Button variant="contained" sx={{ alignSelf: "flex-start" }} disabled={savingRules} onClick={async () => report(await saveSettings({
              "marks.coursework_max": Number(rules.cw), "marks.exam_max": Number(rules.ex), "grading.retake_policy": rules.policy,
              "graduation.required_credits": Number(rules.credits), "graduation.min_cgpa": Number(rules.cgpa),
            }), "Rules saved.")}>Save rules</Button>
          </Stack>
        </CardContent></Card>
      </Async>
    </Page>
  );
}
