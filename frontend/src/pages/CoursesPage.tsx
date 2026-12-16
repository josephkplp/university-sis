/** Student: register for courses of the current semester and manage own registrations. */
import { Alert, Button, Card, CardContent, MenuItem, Stack, TextField, Typography, Chip } from "@mui/material";
import { useState } from "react";
import {
  errorText, useDropRegistrationMutation, useMyRegistrationsQuery, useOfferingsQuery,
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
  const canRegister = settings?.["registration.allow_register"]?.value !== false;
  const canDrop = settings?.["registration.allow_drop"]?.value !== false;
  const [kind, setKind] = useState("normal");
  const [register, { isLoading }] = useRegisterMutation();
  const [drop] = useDropRegistrationMutation();

  const registeredIds = new Set(mine.data?.filter((r) => r.status === "registered").map((r) => r.offering));

  const doRegister = async (offering: number) => {
    const res = await register({ offering, kind });
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show("Registered.");
  };
  const doDrop = async (id: number) => {
    const res = await drop(id);
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show("Course dropped.");
  };

  return (
    <Page title="Courses" subtitle={current ? `Semester ${current.year_label} · S${current.number}${current.registration_open ? "" : " (registration closed)"}` : undefined}>
      {(!canRegister || !canDrop) && (
        <Alert severity="info" sx={{ mb: 2 }}>
          {!canRegister && "Your university registers students at the registry; you cannot register yourself. "}
          {!canDrop && "Dropping a course is done through the registry."}
        </Alert>
      )}
      <Typography variant="h6" sx={{ mb: 1 }}>My registrations</Typography>
      <Async loading={mine.isLoading} error={mine.error}>
        {mine.data?.some((r) => r.status === "registered") ? (
          <Stack spacing={1.5} sx={{ mb: 4 }}>
            {mine.data.filter((r) => r.status === "registered").map((r) => (
              <Card key={r.id}><CardContent sx={{ display: "flex", alignItems: "center", gap: 2, flexWrap: "wrap" }}>
                <Stack sx={{ flex: 1, minWidth: 180 }}>
                  <Typography fontWeight={600}>{r.course_code} · {r.course_title}</Typography>
                  <Typography variant="body2" color="text.secondary">{r.credits} credits</Typography>
                </Stack>
                <Chip size="small" label={r.kind} />
                {canDrop && <Button color="error" onClick={() => doDrop(r.id)}>Drop</Button>}
              </CardContent></Card>
            ))}
          </Stack>
        ) : <Empty text="You have not registered for any course yet." />}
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
                  : canRegister && <Button variant="contained" disabled={isLoading} onClick={() => doRegister(o.id)}>Register</Button>}
              </CardContent></Card>
            ))}
          </Stack>
        ) : <Empty text="No courses are offered for this semester yet." />}
      </Async>
    </Page>
  );
}
