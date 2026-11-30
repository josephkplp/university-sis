/** Staff: students within the person's own part of the hierarchy. */
import { Box, Button, Card, Chip, Dialog, DialogActions, DialogContent, DialogTitle, InputAdornment, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography } from "@mui/material";
import SearchIcon from "@mui/icons-material/Search";
import { useState } from "react";
import { errorText, useRequestDeenrolMutation, useStudentsQuery } from "../api/api";
import type { Profile, StudentRow } from "../api/types";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { can } from "../lib/permissions";

export default function StudentsPage({ profile }: { profile: Profile }) {
  const toast = useToast();
  const { data, isLoading, error } = useStudentsQuery();
  const [query, setQuery] = useState("");
  const [target, setTarget] = useState<StudentRow | null>(null);
  const [reason, setReason] = useState("");
  const [deenrol, { isLoading: sending }] = useRequestDeenrolMutation();
  const canRequest = can(profile, "requests.create");

  const shown = (data ?? []).filter((s) => `${s.student_number} ${s.full_name} ${s.programme_code}`.toLowerCase().includes(query.toLowerCase()));

  const send = async () => {
    if (!target) return;
    const res = await deenrol({ id: target.id, reason });
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show("De-enrolment sent for approval.");
    setTarget(null);
    setReason("");
  };

  return (
    <Page title="Students" subtitle="You see the students of the units you are responsible for.">
      <TextField
        placeholder="Search by name, number or programme" value={query} onChange={(e) => setQuery(e.target.value)} sx={{ mb: 2, maxWidth: 420 }}
        slotProps={{ input: { startAdornment: <InputAdornment position="start"><SearchIcon fontSize="small" /></InputAdornment> } }}
      />
      <Async loading={isLoading} error={error}>
        {shown.length ? (
          <Card><Box sx={{ overflowX: "auto" }}>
            <Table size="small">
              <TableHead><TableRow><TableCell>Number</TableCell><TableCell>Name</TableCell><TableCell>Programme</TableCell><TableCell>Year</TableCell><TableCell>Status</TableCell>{canRequest && <TableCell />}</TableRow></TableHead>
              <TableBody>
                {shown.map((s) => (
                  <TableRow key={s.id} hover>
                    <TableCell>{s.student_number}</TableCell>
                    <TableCell>{s.full_name}</TableCell>
                    <TableCell>{s.programme_code}</TableCell>
                    <TableCell>{s.year_of_study}</TableCell>
                    <TableCell><Chip size="small" label={s.status} color={s.status === "active" ? "success" : "default"} /></TableCell>
                    {canRequest && <TableCell align="right">{s.status === "active" && <Button size="small" color="error" onClick={() => setTarget(s)}>De-enrol</Button>}</TableCell>}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Box></Card>
        ) : <Empty text="No students to show." />}
      </Async>

      <Dialog open={!!target} onClose={() => setTarget(null)} fullWidth maxWidth="xs">
        <DialogTitle>De-enrol {target?.full_name}?</DialogTitle>
        <DialogContent>
          <Typography color="text.secondary" sx={{ mb: 2 }}>This does not happen at once. It is sent through your university's approval chain.</Typography>
          <TextField label="Reason" multiline minRows={2} value={reason} onChange={(e) => setReason(e.target.value)} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setTarget(null)}>Cancel</Button>
          <Button variant="contained" disabled={sending} onClick={send}>Send for approval</Button>
        </DialogActions>
      </Dialog>
    </Page>
  );
}
