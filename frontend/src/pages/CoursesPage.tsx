/** Student: register for courses of the current semester and manage own registrations. */
import { Alert, Button, Card, CardContent, MenuItem, Stack, TextField, Typography, Chip } from "@mui/material";
import { useState } from "react";
import {
  errorText, useAnswerAssignmentMutation, useDropRegistrationMutation, useMyRegistrationsQuery, useOfferingsQuery,
  useRegisterMutation, useSemestersQuery, useSettingsQuery,
} from "../api/api";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";

export default function CoursesPage() {
  const toast = useToast();
  const { data: semesters } = useSemestersQuery();
  const current = semesters?.find((s) => s.is_current);
  const offerings = useOfferingsQuery(current?.id, { skip: !current });
  const mine = useMyRegistrationsQuery();
  const { data: settings } = useSettingsQuery();
  const kinds = (settings?.["registration.kinds"]?.value as string[] | undefined) ?? ["normal"];
  const mode = (settings?.["registration.mode"]?.value as string | undefined) ?? "self";
  const [answer] = useAnswerAssignmentMutation();
  const canRegister = mode !== "assigned" && settings?.["registration.allow_register"]?.value !== false;
  const canDrop = mode !== "self" || settings?.["registration.allow_drop"]?.value !== false;
  const [kind, setKind] = useState("normal");
  const [register, { isLoading }] = useRegisterMutation();
  const [drop] = useDropRegistrationMutation();

  // Only this term's registrations: earlier terms are finished and belong on the Results page.
  const thisTerm = (mine.data ?? []).filter((r) => r.semester === current?.id);
  const registeredIds = new Set(thisTerm.filter((r) => r.status === "registered").map((r) => r.offering));

  const doRegister = async (offering: number) => {
    const res = await register({ offering, kind });
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show(mode === "request" ? "Request sent to your coordinator." : "Registered.");
  };
  const doDrop = async (id: number) => {
    const res = await drop({ id });
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show(mode === "self" ? "Course dropped." : "Drop request sent to your coordinator.");
  };
  const reply = async (id: number, accept: boolean) => {
    const res = await answer({ id, accept });
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show(accept ? "You have joined the course." : "Course declined.");
  };
  const offered = thisTerm.filter((r) => r.status === "assigned");
  const waiting = thisTerm.filter((r) => r.status === "requested" || r.status === "rejected");

  return (
    <Page title="Courses" subtitle={current ? `Semester ${current.year_label} · S${current.number}${current.registration_open ? "" : " (registration closed)"}` : undefined}>
      {(mode !== "self" || !canRegister || !canDrop) && (
        <Alert severity="info" sx={{ mb: 2 }}>
          {mode === "assigned" && "Your coordinator assigns your courses each term. Accept them above to join. "}
          {mode === "request" && "Ask to register or drop; your coordinator accepts or rejects. "}
          {mode === "self" && !canRegister && "Your university registers students at the registry; you cannot register yourself. "}
          {mode === "self" && !canDrop && "Dropping a course is done through the registry."}
        </Alert>
      )}
      {offered.length > 0 && (
        <>
          <Typography variant="h6" sx={{ mb: 1 }}>Courses your coordinator assigned to you</Typography>
          <Stack spacing={1.5} sx={{ mb: 4 }}>
            {offered.map((r) => (
              <Card key={r.id} sx={{ borderLeft: 4, borderColor: "secondary.main" }}><CardContent sx={{ display: "flex", alignItems: "center", gap: 2, flexWrap: "wrap" }}>
                <Stack sx={{ flex: 1, minWidth: 180 }}>
                  <Typography fontWeight={600}>{r.course_code} · {r.course_title}</Typography>
                  <Typography variant="body2" color="text.secondary">{r.credits} credits · accept to join the course</Typography>
                </Stack>
                <Button variant="contained" onClick={() => reply(r.id, true)}>Accept</Button>
                <Button color="error" onClick={() => reply(r.id, false)}>Decline</Button>
              </CardContent></Card>
            ))}
          </Stack>
        </>
      )}
      {waiting.length > 0 && (
        <Stack spacing={1} sx={{ mb: 3 }}>
          {waiting.map((r) => (
            <Alert key={r.id} severity={r.status === "rejected" ? "error" : "info"}>
              {r.course_code}: {r.status === "rejected" ? `rejected by your coordinator${r.note ? ` (${r.note})` : ""}` : "waiting for your coordinator to accept."}
            </Alert>
          ))}
        </Stack>
      )}
      <Typography variant="h6" sx={{ mb: 1 }}>My registrations</Typography>
      <Async loading={mine.isLoading} error={mine.error}>
        {thisTerm.some((r) => r.status === "registered") ? (
          <Stack spacing={1.5} sx={{ mb: 4 }}>
            {thisTerm.filter((r) => r.status === "registered").map((r) => (
              <Card key={r.id}><CardContent sx={{ display: "flex", alignItems: "center", gap: 2, flexWrap: "wrap" }}>
                <Stack sx={{ flex: 1, minWidth: 180 }}>
                  <Typography fontWeight={600}>{r.course_code} · {r.course_title}</Typography>
                  <Typography variant="body2" color="text.secondary">{r.credits} credits</Typography>
                </Stack>
                <Chip size="small" label={r.kind} />
                {r.drop_requested
                  ? <Chip size="small" color="warning" label="Drop requested" />
                  : canDrop && <Button color="error" onClick={() => doDrop(r.id)}>{mode === "self" ? "Drop" : "Ask to drop"}</Button>}
              </CardContent></Card>
            ))}
          </Stack>
        ) : <Empty text="You are not registered for any course this term yet." />}
      </Async>

      <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mt: 4, mb: 1 }} spacing={2}>
        <Typography variant="h6">Available courses</Typography>
        <TextField select label="Registering as" value={kind} onChange={(e) => setKind(e.target.value)} sx={{ maxWidth: 190 }}>
          {kinds.map((k) => <MenuItem key={k} value={k}>{k}</MenuItem>)}
        </TextField>
      </Stack>
      <Async loading={offerings.isLoading} error={offerings.error}>
        {offerings.data?.length ? (
          <Stack spacing={1.5}>
            {offerings.data.map((o) => (
              <Card key={o.id}><CardContent sx={{ display: "flex", alignItems: "center", gap: 2, flexWrap: "wrap" }}>
                <Stack sx={{ flex: 1, minWidth: 180 }}>
                  <Typography fontWeight={600}>{o.course_code} · {o.course_title}</Typography>
                  <Typography variant="body2" color="text.secondary">{o.registered}/{o.capacity} seats taken</Typography>
                </Stack>
                {registeredIds.has(o.id)
                  ? <Chip color="success" label="Registered" />
                  : canRegister && <Button variant="contained" disabled={isLoading} onClick={() => doRegister(o.id)}>{mode === "request" ? "Ask to register" : "Register"}</Button>}
              </CardContent></Card>
            ))}
          </Stack>
        ) : <Empty text="No courses are offered for this semester yet." />}
      </Async>
    </Page>
  );
}
