/** Coordinator: assign the term's courses to a programme's students, and accept or reject requests. */
import { Alert, Box, Button, Card, CardContent, Checkbox, Chip, FormControlLabel, LinearProgress, MenuItem, Stack, Tab, Tabs, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { errorText, useAssignCoursesMutation, useCoordinationOptionsQuery, useCoordinationProgressQuery, useProposeCoursesMutation, useUploadModulesMutation, useCoordinationQueueQuery, useDecideRegistrationMutation } from "../api/api";
import PlanningPanel from "../components/PlanningPanel";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";

export default function CoordinatorPage() {
  const toast = useToast();
  const options = useCoordinationOptionsQuery();
  const queue = useCoordinationQueueQuery();
  const [assign, { isLoading }] = useAssignCoursesMutation();
  const [decide] = useDecideRegistrationMutation();
  const [programme, setProgramme] = useState<number | "">("");
  const [chosen, setChosen] = useState<number[]>([]);
  const [mapText, setMapText] = useState("");
  const [upload] = useUploadModulesMutation();
  const [propose] = useProposeCoursesMutation();
  const overview = useCoordinationProgressQuery(programme === "" ? 0 : programme, { skip: programme === "" });
  const [tab, setTab] = useState<"overview" | "assign" | "requests" | "map" | "plan">("overview");
  const [reasons, setReasons] = useState<Record<number, string>>({});

  const send = async () => {
    if (programme === "") return;
    const res = await assign({ programme, offerings: chosen });
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show(`Offered to students: ${res.data.assigned}. Skipped (already offered or registered): ${res.data.skipped}.`);
  };
  /** Read lines "CODE, stage, core|elective, terms" (terms like 1+3, blank for every term). */
  const parseMap = () =>
    mapText.split("\n").map((l) => l.trim()).filter(Boolean).map((line) => {
      const [code, stage, kind, terms] = line.split(",").map((x) => x.trim());
      return { code, stage: Number(stage) || 1, is_core: (kind ?? "core").toLowerCase() !== "elective", offered_terms: (terms ?? "").split("+").map(Number).filter(Boolean) };
    });
  const saveMap = async () => {
    if (programme === "") return;
    const res = await upload({ programme, modules: parseMap() });
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show(`Module map saved: ${res.data.saved} modules.`);
  };
  const proposeAll = async () => {
    if (programme === "") return;
    const res = await propose({ programme });
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show(`Next courses offered to ${res.data.students} students (${res.data.assigned} offers, ${res.data.skipped} skipped).`);
  };
  const act = async (id: number, action: "approve" | "reject" | "approve-drop" | "reject-drop") => {
    const res = await decide({ id, action, note: reasons[id] ?? "" });
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show("Done. The student has been told.");
  };

  const requests = queue.data?.filter((r) => r.status === "requested") ?? [];
  const drops = queue.data?.filter((r) => r.drop_requested) ?? [];
  const offered = queue.data?.filter((r) => r.status === "assigned") ?? [];

  const Row = ({ r, kind }: { r: NonNullable<typeof queue.data>[number]; kind: "register" | "drop" }) => (
    <Card><CardContent>
      <Typography fontWeight={600}>{r.student_name} · {r.student_number}</Typography>
      <Typography variant="body2" color="text.secondary">{kind === "drop" ? "wants to drop" : "asks to register for"} {r.course_code} {r.course_title} · {r.credits} credits{r.note && kind === "drop" ? ` · "${r.note}"` : ""}</Typography>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={1} sx={{ mt: 1.5 }}>
        <TextField size="small" label="Reason (shown to the student when rejecting)" value={reasons[r.id] ?? ""} onChange={(e) => setReasons({ ...reasons, [r.id]: e.target.value })} sx={{ flex: 1 }} />
        <Button variant="contained" onClick={() => act(r.id, kind === "drop" ? "approve-drop" : "approve")}>Accept</Button>
        <Button color="error" onClick={() => act(r.id, kind === "drop" ? "reject-drop" : "reject")}>Reject</Button>
      </Stack>
    </CardContent></Card>
  );

  return (
    <Page title="Coordination" subtitle="Everything a coordinator does, in one place: each programme, the term's courses, the module map and student requests.">
      <Tabs value={tab} onChange={(_, v) => setTab(v)} variant="scrollable" sx={{ mb: 2 }}>
        <Tab value="overview" label="Programmes" />
        <Tab value="assign" label="Assign courses" />
        <Tab value="map" label="Module map" />
        <Tab value="plan" label="Lecturers and timetable" />
        <Tab value="requests" label={`Requests${requests.length + drops.length ? ` (${requests.length + drops.length})` : ""}`} />
      </Tabs>
      {tab === "overview" && (
        <Async loading={options.isLoading} error={options.error}>
          <Stack spacing={1.5}>
            {options.data?.programmes.length === 0 && <Empty text="No programmes in your area yet." />}
            {options.data?.programmes.map((p) => (
              <Card key={p.id}><CardContent>
                <Stack direction={{ xs: "column", sm: "row" }} justifyContent="space-between" alignItems={{ sm: "center" }} spacing={1}>
                  <Box><Typography fontWeight={600}>{p.name}</Typography><Typography variant="body2" color="text.secondary">{p.students} active students</Typography></Box>
                  <Stack direction="row" spacing={1}>
                    <Button size="small" variant="contained" onClick={() => { setProgramme(p.id); setTab("assign"); }}>Assign courses</Button>
                    <Button size="small" onClick={() => { setProgramme(p.id); setTab("map"); }}>Module map</Button>
                  </Stack>
                </Stack>
              </CardContent></Card>
            ))}
            <Typography variant="body2" color="text.secondary">You coordinate every programme listed here. Pick one to work on it.</Typography>
          </Stack>
        </Async>
      )}
      {tab === "assign" && <Async loading={options.isLoading} error={options.error}>
        {options.data && (
          <Card sx={{ mb: 3 }}><CardContent>
            <Typography variant="h6" sx={{ mb: 1.5 }}>Assign this term's courses</Typography>
            <Stack spacing={2} sx={{ maxWidth: 640 }}>
              <TextField select label="Programme" value={programme} onChange={(e) => setProgramme(Number(e.target.value))} helperText="Every active student of the programme is offered the courses you tick.">
                {options.data.programmes.map((p) => <MenuItem key={p.id} value={p.id}>{p.name} ({p.students} active students)</MenuItem>)}
              </TextField>
              <Box sx={{ maxHeight: 360, overflowY: "auto" }}>
                {programme === "" && <Typography color="text.secondary">Choose a programme to see the courses on offer this term.</Typography>}
                {programme !== "" && options.data.offerings.length === 0 && <Alert severity="info">No courses are on offer for the current term yet.</Alert>}
                {programme !== "" && options.data.offerings.map((o) => (
                  <FormControlLabel key={o.id} sx={{ display: "flex" }} label={`${o.course_code} · ${o.course_title} (${o.credits} credits)`}
                    control={<Checkbox checked={chosen.includes(o.id)} onChange={(e) => setChosen(e.target.checked ? [...chosen, o.id] : chosen.filter((x) => x !== o.id))} />} />
                ))}
              </Box>
              <Button variant="contained" disabled={isLoading || programme === "" || chosen.length === 0} onClick={send} sx={{ alignSelf: "flex-start" }}>Offer to students</Button>
            </Stack>
          </CardContent></Card>
        )}
      </Async>}

      {tab === "plan" && <PlanningPanel />}
      {tab === "map" && <TextField select label="Programme" value={programme} onChange={(e) => setProgramme(Number(e.target.value))} sx={{ mb: 2, minWidth: 320 }}>
        {options.data?.programmes.map((p) => <MenuItem key={p.id} value={p.id}>{p.name}</MenuItem>)}
      </TextField>}
      {tab === "map" && programme !== "" && (
        <Card sx={{ mb: 3 }}><CardContent>
          <Typography variant="h6" sx={{ mb: 0.5 }}>Module map of the programme</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
            Submit all modules once. One per line: <b>code, stage, core or elective, terms</b>. Stage 1 is first. Terms are the trimesters the module runs in, joined with +, or blank for every term. Example: <code>CS201, 2, core, 1+3</code>. Students then move along the map by passing modules, whenever they joined.
          </Typography>
          <TextField multiline minRows={4} fullWidth value={mapText} onChange={(e) => setMapText(e.target.value)} placeholder={"CS101, 1, core\nCS102, 2, core\nCS103, 2, core, 2\nCS150, 3, elective"} />
          <Stack direction="row" spacing={1} sx={{ mt: 1.5 }}>
            <Button variant="contained" disabled={!mapText.trim()} onClick={saveMap}>Save module map</Button>
            <Button variant="outlined" onClick={proposeAll}>Offer each student their next courses</Button>
          </Stack>
          {overview.data && overview.data.students.length > 0 && (
            <Box sx={{ mt: 2 }}>
              <Typography variant="subtitle2" sx={{ mb: 1 }}>Where each student is ({overview.data.modules} modules in the map)</Typography>
              <Stack spacing={1}>
                {overview.data.students.map((s) => (
                  <Box key={s.id}>
                    <Typography variant="body2"><b>{s.name}</b> · {s.student_number} · {s.modules_passed}/{s.modules_total} passed{s.failed ? ` · ${s.failed} to retake` : ""} · next: {s.proposed.join(", ") || "nothing available"}</Typography>
                    <LinearProgress variant="determinate" value={s.percent} sx={{ height: 6, borderRadius: 3 }} />
                  </Box>
                ))}
              </Stack>
            </Box>
          )}
        </CardContent></Card>
      )}

      {tab === "requests" && <Async loading={queue.isLoading} error={queue.error}>
        <Typography variant="h6" sx={{ mb: 1 }}>Requests to register</Typography>
        {requests.length ? <Stack spacing={1.5} sx={{ mb: 3 }}>{requests.map((r) => <Row key={r.id} r={r} kind="register" />)}</Stack> : <Box sx={{ mb: 3 }}><Empty text="No registration requests." /></Box>}
        <Typography variant="h6" sx={{ mb: 1 }}>Requests to drop</Typography>
        {drops.length ? <Stack spacing={1.5} sx={{ mb: 3 }}>{drops.map((r) => <Row key={r.id} r={r} kind="drop" />)}</Stack> : <Box sx={{ mb: 3 }}><Empty text="No drop requests." /></Box>}
        <Typography variant="h6" sx={{ mb: 1 }}>Offered, waiting for the student</Typography>
        {offered.length ? (
          <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap">
            {offered.map((r) => <Chip key={r.id} variant="outlined" label={`${r.student_number} · ${r.course_code}`} />)}
          </Stack>
        ) : <Empty text="Nothing waiting for a student to accept." />}
      </Async>}
    </Page>
  );
}
