/** Lecturers: enter coursework and exam marks per course, then submit them for approval. */
import { Alert, Box, Button, Card, Chip, MenuItem, Table, TableBody, TableCell, TableHead, TableRow, TextField } from "@mui/material";
import { useState } from "react";
import type { Profile } from "../api/types";
import {
  errorText, useEnterMarksMutation, useOfferingRegistrationsQuery, useOfferingResultsQuery,
  useMyTeachingQuery, useOfferingsQuery, useSemestersQuery, useSettingsQuery, useSubmitResultMutation,
} from "../api/api";
import { gridTableSx } from "../components/GridTable";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { can } from "../lib/permissions";
import { marksSchema } from "../lib/schemas";

type Draft = { coursework: string; exam: string };

export default function MarksPage({ profile }: { profile: Profile }) {
  const toast = useToast();
  const { data: semesters } = useSemestersQuery();
  const current = semesters?.find((s) => s.is_current);
  // Lecturers see the courses they teach; whoever may override marks (e.g. the Registrar) sees every course.
  const everyCourse = can(profile, "marks.override");
  const allCourses = useOfferingsQuery(current?.id, { skip: !current || !everyCourse });
  const myCourses = useMyTeachingQuery(current?.id, { skip: !current || everyCourse });
  const offerings = everyCourse ? allCourses : myCourses;
  const { data: settings } = useSettingsQuery();
  const cwMax = Number(settings?.["marks.coursework_max"]?.value ?? 40);
  const exMax = Number(settings?.["marks.exam_max"]?.value ?? 60);
  const [offering, setOffering] = useState<number | "">("");
  const regs = useOfferingRegistrationsQuery(offering as number, { skip: offering === "" });
  const results = useOfferingResultsQuery(offering as number, { skip: offering === "" });
  const [drafts, setDrafts] = useState<Record<number, Draft>>({});
  const [enter] = useEnterMarksMutation();
  const [submit] = useSubmitResultMutation();

  const resultOf = (registration: number) => results.data?.find((r) => r.registration === registration);
  const students = (regs.data ?? [])
    .filter((r) => r.status === "registered")
    .sort((a, b) => (a.student_name ?? "").localeCompare(b.student_name ?? ""));

  const save = async (registration: number) => {
    const d = drafts[registration];
    const parsed = marksSchema(cwMax, exMax).safeParse(d);
    if (!parsed.success) return toast.show(parsed.error.issues[0].message, "error");
    const res = await enter({ registration, ...parsed.data });
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show("Marks saved as draft.");
  };
  const send = async (id: number) => {
    const res = await submit(id);
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show("Sent for approval.");
  };

  return (
    <Page title="Marks" subtitle={`Coursework out of ${cwMax}, exam out of ${exMax} (set by your university).`}>
      <TextField select label="Course" value={offering} onChange={(e) => setOffering(Number(e.target.value))} sx={{ maxWidth: 420, mb: 3 }}>
        {(offerings.data ?? []).map((o) => <MenuItem key={o.id} value={o.id}>{o.course_code} · {o.course_title}</MenuItem>)}
      </TextField>
      {offering === "" ? <Empty text={offerings.data && offerings.data.length === 0 ? "You are not teaching any course this term." : "Choose a course to enter marks."} /> : (
        <Async loading={regs.isLoading || results.isLoading} error={regs.error ?? results.error}>
          {students.length ? (
            <Card><Box sx={{ overflowX: "auto" }}>
              <Table size="small" sx={gridTableSx}>
                <TableHead><TableRow>
                  <TableCell align="center">No.</TableCell><TableCell>Student number</TableCell><TableCell>Name</TableCell>
                  <TableCell align="center">Coursework (/{cwMax})</TableCell><TableCell align="center">Exam (/{exMax})</TableCell>
                  <TableCell align="center">Total (/100)</TableCell><TableCell align="center">Grade</TableCell>
                  <TableCell align="center">Status</TableCell><TableCell align="center">Action</TableCell>
                </TableRow></TableHead>
                <TableBody>
                  {students.map((r, i) => {
                    const res = resultOf(r.id);
                    const locked = res && res.status !== "draft";
                    const d = drafts[r.id] ?? { coursework: res?.coursework ?? "", exam: res?.exam ?? "" };
                    return (
                      <TableRow key={r.id}>
                        <TableCell align="center">{i + 1}</TableCell>
                        <TableCell sx={{ whiteSpace: "nowrap" }}>{r.student_number ?? `#${r.student}`}</TableCell>
                        <TableCell>{r.student_name ?? ""}</TableCell>
                        <TableCell align="center"><TextField disabled={!!locked} value={d.coursework} onChange={(e) => setDrafts({ ...drafts, [r.id]: { ...d, coursework: e.target.value } })} size="small" sx={{ width: 90 }} slotProps={{ htmlInput: { "aria-label": `Coursework for ${r.student_name}` } }} /></TableCell>
                        <TableCell align="center"><TextField disabled={!!locked} value={d.exam} onChange={(e) => setDrafts({ ...drafts, [r.id]: { ...d, exam: e.target.value } })} size="small" sx={{ width: 90 }} slotProps={{ htmlInput: { "aria-label": `Exam for ${r.student_name}` } }} /></TableCell>
                        <TableCell align="center">{res?.total ?? "—"}</TableCell>
                        <TableCell align="center"><b>{res?.total ? res.letter : "—"}</b></TableCell>
                        <TableCell align="center"><Chip size="small" label={res?.status ?? "no marks"} color={res?.status === "approved" ? "success" : "default"} /></TableCell>
                        <TableCell align="center" sx={{ whiteSpace: "nowrap" }}>
                          {!locked && <Button size="small" onClick={() => save(r.id)}>Save</Button>}
                          {res && res.status === "draft" && res.total && <Button size="small" variant="contained" onClick={() => send(res.id)}>Submit</Button>}
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </Box></Card>
          ) : <Empty text="No students registered for this course." />}
          {results.data?.some((r) => r.return_note) && (
            <Alert severity="warning" sx={{ mt: 2 }}>Some marks were returned: {results.data.find((r) => r.return_note)?.return_note}</Alert>
          )}
        </Async>
      )}
    </Page>
  );
}
