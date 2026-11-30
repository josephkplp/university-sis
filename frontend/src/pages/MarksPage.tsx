/** Lecturers: enter coursework and exam marks per course, then submit them for approval. */
import { Alert, Box, Button, Card, Chip, MenuItem, Table, TableBody, TableCell, TableHead, TableRow, TextField } from "@mui/material";
import { useState } from "react";
import {
  errorText, useEnterMarksMutation, useOfferingRegistrationsQuery, useOfferingResultsQuery,
  useOfferingsQuery, useSemestersQuery, useSettingsQuery, useSubmitResultMutation,
} from "../api/api";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { marksSchema } from "../lib/schemas";

type Draft = { coursework: string; exam: string };

export default function MarksPage() {
  const toast = useToast();
  const { data: semesters } = useSemestersQuery();
  const current = semesters?.find((s) => s.is_current);
  const offerings = useOfferingsQuery(current?.id, { skip: !current });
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
      {offering === "" ? <Empty text="Choose a course to enter marks." /> : (
        <Async loading={regs.isLoading || results.isLoading} error={regs.error ?? results.error}>
          {regs.data?.filter((r) => r.status === "registered").length ? (
            <Card><Box sx={{ overflowX: "auto" }}>
              <Table size="small">
                <TableHead><TableRow><TableCell>Student</TableCell><TableCell>Coursework</TableCell><TableCell>Exam</TableCell><TableCell>Total / grade</TableCell><TableCell>Status</TableCell><TableCell /></TableRow></TableHead>
                <TableBody>
                  {regs.data.filter((r) => r.status === "registered").map((r) => {
                    const res = resultOf(r.id);
                    const locked = res && res.status !== "draft";
                    const d = drafts[r.id] ?? { coursework: res?.coursework ?? "", exam: res?.exam ?? "" };
                    return (
                      <TableRow key={r.id}>
                        <TableCell>#{r.student}</TableCell>
                        <TableCell><TextField disabled={!!locked} value={d.coursework} onChange={(e) => setDrafts({ ...drafts, [r.id]: { ...d, coursework: e.target.value } })} sx={{ width: 90 }} /></TableCell>
                        <TableCell><TextField disabled={!!locked} value={d.exam} onChange={(e) => setDrafts({ ...drafts, [r.id]: { ...d, exam: e.target.value } })} sx={{ width: 90 }} /></TableCell>
                        <TableCell>{res?.total ? `${res.total} · ${res.letter}` : "—"}</TableCell>
                        <TableCell><Chip size="small" label={res?.status ?? "no marks"} color={res?.status === "approved" ? "success" : "default"} /></TableCell>
                        <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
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
