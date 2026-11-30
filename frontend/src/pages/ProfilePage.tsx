/** Student: personal details. Students edit only their phone; other changes go through approval. */
import { Alert, Button, Card, CardContent, MenuItem, Stack, TextField, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import {
  errorText, useConfirmBiodataMutation, useMyStudentQuery, useProgrammesQuery,
  useRequestProgrammeChangeMutation, useSaveMyPhoneMutation,
} from "../api/api";
import { Async, Page } from "../components/Page";
import { useToast } from "../components/Toast";

export default function ProfilePage() {
  const toast = useToast();
  const { data, isLoading, error } = useMyStudentQuery();
  const { data: programmes } = useProgrammesQuery();
  const [phone, setPhone] = useState("");
  const [programme, setProgramme] = useState("");
  const [reason, setReason] = useState("");
  const [savePhone] = useSaveMyPhoneMutation();
  const [confirm] = useConfirmBiodataMutation();
  const [change] = useRequestProgrammeChangeMutation();
  useEffect(() => { if (data) setPhone(data.phone); }, [data]);

  const run = async (promise: Promise<unknown>, ok: string) => {
    const res = (await promise) as { error?: unknown };
    toast.show(res.error ? errorText(res.error) : ok, res.error ? "error" : "success");
  };

  return (
    <Page title="My profile" subtitle="Some details are fixed by the university and cannot be changed here.">
      <Async loading={isLoading} error={error}>
        {data && (
          <Stack spacing={3}>
            <Card><CardContent>
              <Stack spacing={1}>
                <Typography variant="h6">{data.full_name}</Typography>
                <Typography color="text.secondary">{data.student_number} · {data.programme_name}</Typography>
                <Typography color="text.secondary">{data.email} · Year {data.year_of_study} · {data.status}</Typography>
              </Stack>
            </CardContent></Card>

            <Card><CardContent>
              <Typography variant="h6" sx={{ mb: 2 }}>Contact</Typography>
              <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
                <TextField label="Phone" value={phone} onChange={(e) => setPhone(e.target.value)} />
                <Button variant="contained" onClick={() => run(savePhone({ phone }), "Phone saved.")}>Save</Button>
              </Stack>
            </CardContent></Card>

            <Card><CardContent>
              <Typography variant="h6" sx={{ mb: 1 }}>Confirm my details</Typography>
              {data.biodata_confirmed_at
                ? <Alert severity="success">You confirmed your details.</Alert>
                : <Button variant="outlined" onClick={() => run(confirm(), "Thank you, your details are confirmed.")}>My details are correct</Button>}
            </CardContent></Card>

            <Card><CardContent>
              <Typography variant="h6" sx={{ mb: 1 }}>Ask to change programme</Typography>
              <Typography color="text.secondary" sx={{ mb: 2 }}>This affects your academic record, so it is sent to the people your university has chosen to approve it.</Typography>
              <Stack spacing={2}>
                <TextField select label="New programme" value={programme} onChange={(e) => setProgramme(e.target.value)}>
                  {(programmes ?? []).filter((p) => p.id !== data.programme).map((p) => <MenuItem key={p.id} value={p.id}>{p.code} · {p.name}</MenuItem>)}
                </TextField>
                <TextField label="Reason" multiline minRows={2} value={reason} onChange={(e) => setReason(e.target.value)} />
                <Button variant="contained" disabled={!programme} onClick={() => run(change({ programme: Number(programme), reason }), "Request sent for approval.")}>Send request</Button>
              </Stack>
            </CardContent></Card>
          </Stack>
        )}
      </Async>
    </Page>
  );
}
