/**
 * Admissions: how students are registered. Staff record an application (or review one),
 * then admit it: the system creates the student's login and record, gives them a student
 * number in the university's format, and the automation rules issue the first invoice.
 */
import HowToRegIcon from "@mui/icons-material/HowToReg";
import NoteAddIcon from "@mui/icons-material/NoteAdd";
import {
  Alert, Box, Button, Card, Checkbox, Chip, Dialog, DialogActions, DialogContent, DialogTitle, FormControlLabel, MenuItem, Radio,
  RadioGroup, Stack, Tab, Table, TableBody, TableCell, TableHead, TableRow, Tabs, TextField, Typography,
} from "@mui/material";
import { useState } from "react";
import {
  errorText, useAddApplicationMutation, useApplicationsQuery, useOfferLetterQuery, useSetConditionMutation, useDecideApplicationMutation, useProgrammesQuery,
  useSemestersQuery,
} from "../api/api";
import type { ApplicationRow, SiteInfo } from "../api/types";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { temporaryPassword } from "./PeoplePage";

const EMPTY = { first_name: "", last_name: "", email: "", phone: "", programme: "", entry_semester: "" };

export default function AdmissionsPage({ site }: { site?: SiteInfo }) {
  const toast = useToast();
  const applications = useApplicationsQuery();
  const programmes = useProgrammesQuery();
  const semesters = useSemestersQuery();
  const [addApplication, { isLoading: saving }] = useAddApplicationMutation();
  const [decide, { isLoading: deciding }] = useDecideApplicationMutation();
  const [tab, setTab] = useState<ApplicationRow["status"]>("submitted");
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState(EMPTY);
  const [problem, setProblem] = useState<string | null>(null);
  const [admitting, setAdmitting] = useState<ApplicationRow | null>(null);
  const [signin, setSignin] = useState("password");
  const [offerFor, setOfferFor] = useState<number | null>(null);
  const [rejecting, setRejecting] = useState<ApplicationRow | null>(null);
  const [note, setNote] = useState("");
  const [handover, setHandover] = useState<{ email: string; number: string; password: string | null } | null>(null);

  const workspace = site?.google?.domain ?? "";
  const googleOn = Boolean(site?.google?.enabled && workspace);
  const programmeName = (id: number) => programmes.data?.find((p) => p.id === id)?.name ?? `#${id}`;
  const termName = (id: number) => {
    const s = semesters.data?.find((t) => t.id === id);
    return s ? `${s.year_label} term ${s.number}` : `#${id}`;
  };
  const set = (key: keyof typeof EMPTY) => (e: { target: { value: string } }) => setForm({ ...form, [key]: e.target.value });

  const save = async () => {
    setProblem(null);
    const res = await addApplication({
      ...form, email: form.email.trim().toLowerCase(), programme: Number(form.programme),
      entry_semester: Number(form.entry_semester),
    });
    if ("error" in res) return setProblem(errorText(res.error));
    setOpen(false);
    setForm(EMPTY);
    toast.show("Application recorded.");
  };

  const admit = async () => {
    if (!admitting) return;
    const password = signin === "password" ? temporaryPassword() : null;
    const res = await decide({ id: admitting.id, verb: "admit", password });
    if ("error" in res) return toast.show(errorText(res.error), "error");
    setHandover({ email: admitting.email, number: res.data?.student_number ?? "", password });
    setAdmitting(null);
  };

  const reject = async () => {
    if (!rejecting) return;
    const res = await decide({ id: rejecting.id, verb: "reject", note });
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show("Application rejected.");
    setRejecting(null);
    setNote("");
  };

  const openAdmit = (a: ApplicationRow) => {
    setSignin(googleOn && a.email.endsWith(`@${workspace}`) ? "google" : "password");
    setAdmitting(a);
  };

  const shown = (applications.data ?? []).filter((a) => a.status === tab);

  return (
    <Page
      title="Admissions"
      subtitle="Students are registered by admitting their application. Admission creates their login and student number."
      actions={<Button variant="contained" startIcon={<NoteAddIcon />} onClick={() => setOpen(true)}>New application</Button>}
    >
      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }}>
        <Tab value="submitted" label="Waiting" />
        <Tab value="admitted" label="Admitted" />
        <Tab value="rejected" label="Rejected" />
      </Tabs>
      <Async loading={applications.isLoading} error={applications.error}>
        {shown.length ? (
          <Card><Box sx={{ overflowX: "auto" }}>
            <Table size="small">
              <TableHead><TableRow>
                <TableCell>Applicant</TableCell><TableCell>Email</TableCell><TableCell>Programme</TableCell>
                <TableCell>Entry</TableCell><TableCell />
              </TableRow></TableHead>
              <TableBody>
                {shown.map((a) => (
                  <TableRow key={a.id} hover>
                    <TableCell>{a.first_name} {a.last_name}</TableCell>
                    <TableCell>{a.email}</TableCell>
                    <TableCell>{programmeName(a.programme)}</TableCell>
                    <TableCell>{termName(a.entry_semester)}</TableCell>
                    <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
                      {a.status === "submitted" ? (
                        <>
                          <Button size="small" variant="contained" startIcon={<HowToRegIcon />} onClick={() => openAdmit(a)}>Admit</Button>
                          <Button size="small" color="error" onClick={() => setRejecting(a)}>Reject</Button>
                        </>
                      ) : (
                        <>
                          {a.admission_stage && <Chip size="small" label={a.admission_stage} color={a.admission_stage === "full" ? "success" : "warning"} sx={{ mr: 1 }} />}
                          {a.status === "admitted" && <Button size="small" onClick={() => setOfferFor(a.id)}>Offer and conditions</Button>}
                          {a.status !== "admitted" && <Chip size="small" label={a.status} />}
                        </>
                      )}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Box></Card>
        ) : <Empty text="No applications here." />}
      </Async>

      <Dialog open={open} onClose={() => setOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>New application</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {problem && <Alert severity="error">{problem}</Alert>}
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
              <TextField label="First name" value={form.first_name} onChange={set("first_name")} fullWidth />
              <TextField label="Last name" value={form.last_name} onChange={set("last_name")} fullWidth />
            </Stack>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
              <TextField label="Email" type="email" value={form.email} onChange={set("email")} fullWidth />
              <TextField label="Phone" value={form.phone} onChange={set("phone")} fullWidth />
            </Stack>
            <TextField select label="Programme" value={form.programme} onChange={set("programme")}>
              {(programmes.data ?? []).map((p) => <MenuItem key={p.id} value={String(p.id)}>{p.name}</MenuItem>)}
            </TextField>
            <TextField select label="Entry term" value={form.entry_semester} onChange={set("entry_semester")}>
              {(semesters.data ?? []).map((s) => <MenuItem key={s.id} value={String(s.id)}>{termName(s.id)}</MenuItem>)}
            </TextField>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)}>Cancel</Button>
          <Button variant="contained" disabled={saving || !form.email || !form.programme || !form.entry_semester} onClick={save}>Save</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={!!admitting} onClose={() => setAdmitting(null)} fullWidth maxWidth="sm">
        <DialogTitle>Admit {admitting?.first_name} {admitting?.last_name}</DialogTitle>
        <DialogContent>
          <Typography color="text.secondary" sx={{ mb: 2 }}>
            {admitting && programmeName(admitting.programme)}, starting {admitting && termName(admitting.entry_semester)}.
            The student number is given automatically and the first invoice is issued by the automation rules.
          </Typography>
          <Typography variant="subtitle2">How the student signs in</Typography>
          <RadioGroup value={signin} onChange={(e) => setSignin(e.target.value)}>
            <FormControlLabel value="password" control={<Radio />} label="Temporary password (shown once)" />
            <FormControlLabel value="google" control={<Radio />}
              disabled={!googleOn || !admitting?.email.endsWith(`@${workspace}`)}
              label={googleOn ? `Sign in with Google (needs an @${workspace} email)` : "Sign in with Google (not turned on)"} />
          </RadioGroup>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAdmitting(null)}>Cancel</Button>
          <Button variant="contained" disabled={deciding} onClick={admit}>Admit</Button>
        </DialogActions>
      </Dialog>

      <OfferDialog application={(applications.data ?? []).find((a) => a.id === offerFor) ?? null} onClose={() => setOfferFor(null)} />

      <Dialog open={!!rejecting} onClose={() => setRejecting(null)} fullWidth maxWidth="xs">
        <DialogTitle>Reject this application?</DialogTitle>
        <DialogContent>
          <TextField label="Reason (optional)" multiline minRows={2} value={note} onChange={(e) => setNote(e.target.value)} sx={{ mt: 1 }} fullWidth />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRejecting(null)}>Cancel</Button>
          <Button color="error" variant="contained" onClick={reject}>Reject</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={!!handover} onClose={() => setHandover(null)} fullWidth maxWidth="xs">
        <DialogTitle>Admitted: give these details to the student</DialogTitle>
        <DialogContent>
          <Typography>Student number: <b>{handover?.number}</b></Typography>
          <Typography>Address: <b>{window.location.origin}</b></Typography>
          <Typography>Email: <b>{handover?.email}</b></Typography>
          {handover?.password
            ? <Typography>Temporary password: <b style={{ fontFamily: "monospace" }}>{handover.password}</b></Typography>
            : <Typography>They choose <b>Sign in with Google</b> with their {workspace} account.</Typography>}
        </DialogContent>
        <DialogActions><Button variant="contained" onClick={() => setHandover(null)}>Done</Button></DialogActions>
      </Dialog>
    </Page>
  );
}

/** The offer letter (from the university's own text) and the checklist of conditions for one admitted applicant. */
function OfferDialog({ application, onClose }: { application: ApplicationRow | null; onClose: () => void }) {
  const toast = useToast();
  const letter = useOfferLetterQuery(application?.id ?? 0, { skip: !application });
  const [setCondition] = useSetConditionMutation();
  const tick = async (condition: string, met: boolean) => {
    if (!application) return;
    const res = await setCondition({ id: application.id, condition, met });
    if ("error" in res) toast.show(errorText(res.error), "error");
  };
  return (
    <Dialog open={!!application} onClose={onClose} fullWidth maxWidth="md">
      <DialogTitle>Offer for {application?.first_name} {application?.last_name}</DialogTitle>
      <DialogContent>
        {application?.admission_stage === "provisional" && (application.accepted_at
          ? <Alert severity="info" sx={{ mb: 2 }}>The student has accepted the offer. Full admission follows once every condition below is met.</Alert>
          : <Alert severity="warning" sx={{ mb: 2 }}>Provisional admission. The student has not yet accepted the offer.</Alert>)}
        {application?.admission_stage === "full" && <Alert severity="success" sx={{ mb: 2 }}>Fully admitted.</Alert>}
        {application && application.conditions.length > 0 && (
          <Box sx={{ mb: 2 }}>
            <Typography variant="subtitle2">Conditions</Typography>
            {application.conditions.map((c) => (
              <FormControlLabel key={c.text} sx={{ display: "flex" }} label={c.text}
                control={<Checkbox checked={c.met} disabled={application.admission_stage !== "provisional"} onChange={(e) => tick(c.text, e.target.checked)} />} />
            ))}
          </Box>
        )}
        <Typography variant="subtitle2">Letter</Typography>
        <Box sx={{ whiteSpace: "pre-wrap", p: 2, border: 1, borderColor: "divider", borderRadius: 2, fontSize: 14 }}>{letter.data?.text}</Box>
      </DialogContent>
      <DialogActions>
        <Button onClick={() => window.print()}>Print</Button>
        <Button variant="contained" onClick={onClose}>Close</Button>
      </DialogActions>
    </Dialog>
  );
}
