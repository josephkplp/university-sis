/**
 * Staff, organised by faculty. Administrators (``users.manage``) enrol a member of staff in one
 * step: their login (temporary password or Google Workspace), the staff record with its number,
 * where they work, and their role there (e.g. Lecturer, or Dean as head of a faculty).
 */
import PersonAddIcon from "@mui/icons-material/PersonAdd";
import SearchIcon from "@mui/icons-material/Search";
import {
  Alert, Box, Button, Card, Chip, Dialog, DialogActions, DialogContent, DialogTitle, FormControlLabel, InputAdornment,
  MenuItem, Radio, RadioGroup, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography,
} from "@mui/material";
import { useState } from "react";
import { errorText, useEnrolStaffMutation, useOrgUnitsQuery, useRolesQuery, useStaffQuery } from "../api/api";
import type { Profile, SiteInfo } from "../api/types";
import { byFaculty, FacultyTabs, inFaculty } from "../components/FacultyTabs";
import { Async, Empty, Page } from "../components/Page";
import { can } from "../lib/permissions";

const EMPTY = { first_name: "", last_name: "", email: "", signin: "password", unit: "", title: "Lecturer", role: "", position: "member" };

export default function StaffPage({ profile, site }: { profile: Profile; site?: SiteInfo }) {
  const staff = useStaffQuery();
  const units = useOrgUnitsQuery();
  const roles = useRolesQuery(undefined, { skip: !can(profile, "users.manage") });
  const [enrol, { isLoading }] = useEnrolStaffMutation();
  const [query, setQuery] = useState("");
  const [faculty, setFaculty] = useState("");
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState(EMPTY);
  const [problem, setProblem] = useState<string | null>(null);
  const [handover, setHandover] = useState<{ name: string; number: string; email: string; password: string | null } | null>(null);
  const canEnrol = can(profile, "users.manage");
  const workspace = site?.google?.domain ?? "";
  const googleOn = Boolean(site?.google?.enabled && workspace);
  const set = (key: keyof typeof EMPTY) => (e: { target: { value: string } }) => setForm({ ...form, [key]: e.target.value });

  const openDialog = () => {
    const lecturer = roles.data?.find((r) => r.code === "lecturer");
    setForm({ ...EMPTY, role: lecturer ? String(lecturer.id) : "" });
    setProblem(null);
    setOpen(true);
  };

  const submit = async () => {
    setProblem(null);
    const email = form.email.trim().toLowerCase();
    if (form.signin === "google" && !email.endsWith(`@${workspace}`)) {
      return setProblem(`Google sign-in only accepts ${workspace} accounts. Use an @${workspace} email or a temporary password.`);
    }
    const res = await enrol({
      ...form, email, unit: form.unit ? Number(form.unit) : null, role: form.role ? Number(form.role) : null,
    });
    if ("error" in res) return setProblem(errorText(res.error));
    setOpen(false);
    setHandover({
      name: res.data.staff.full_name, number: res.data.staff.staff_number, email, password: res.data.one_time_password,
    });
  };

  const matching = (staff.data ?? []).filter((s) =>
    `${s.full_name} ${s.email} ${s.staff_number} ${s.unit_name} ${s.roles.join(" ")}`.toLowerCase().includes(query.toLowerCase()));
  const shown = inFaculty(matching, faculty);

  return (
    <Page
      title="Staff"
      subtitle="Organised by faculty. Enrolling a member of staff creates their login, staff number and role."
      actions={canEnrol ? <Button variant="contained" startIcon={<PersonAddIcon />} onClick={openDialog}>Enrol staff</Button> : undefined}
    >
      <TextField
        placeholder="Search by name, email, number, unit or role" value={query} onChange={(e) => setQuery(e.target.value)} sx={{ mb: 2, maxWidth: 460 }}
        slotProps={{ input: { startAdornment: <InputAdornment position="start"><SearchIcon fontSize="small" /></InputAdornment> } }}
      />
      <Async loading={staff.isLoading} error={staff.error}>
        <FacultyTabs rows={matching} value={faculty} onChange={setFaculty} />
        {shown.length ? byFaculty(shown).map(([name, members]) => (
          <Card key={name} sx={{ mb: 2 }}>
            <Typography variant="h6" sx={{ px: 2, pt: 2 }}>{name}</Typography>
            <Typography variant="body2" color="text.secondary" sx={{ px: 2, pb: 1 }}>{members.length} member{members.length === 1 ? "" : "s"} of staff</Typography>
            <Box sx={{ overflowX: "auto" }}>
              <Table size="small">
                <TableHead><TableRow>
                  <TableCell>Number</TableCell><TableCell>Name</TableCell><TableCell>Title</TableCell><TableCell>Unit</TableCell>
                  <TableCell>Roles</TableCell><TableCell>Email</TableCell>
                </TableRow></TableHead>
                <TableBody>
                  {members.map((s) => (
                    <TableRow key={s.id} hover>
                      <TableCell sx={{ whiteSpace: "nowrap" }}>{s.staff_number}</TableCell>
                      <TableCell>{s.full_name}{!s.is_active && <Chip size="small" label="disabled" sx={{ ml: 1 }} />}</TableCell>
                      <TableCell>{s.title || "-"}</TableCell>
                      <TableCell>{s.unit_name || "Whole university"}</TableCell>
                      <TableCell>{s.roles.map((r) => <Chip key={r} size="small" label={r} sx={{ mr: 0.5 }} />)}</TableCell>
                      <TableCell>{s.email}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </Box>
          </Card>
        )) : <Empty text="No staff to show." />}
      </Async>

      <Dialog open={open} onClose={() => setOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Enrol a member of staff</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {problem && <Alert severity="error">{problem}</Alert>}
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
              <TextField label="First name" value={form.first_name} onChange={set("first_name")} />
              <TextField label="Last name" value={form.last_name} onChange={set("last_name")} />
            </Stack>
            <TextField label="Email" type="email" value={form.email} onChange={set("email")}
              helperText={googleOn ? `For Google sign-in this must be their @${workspace} account.` : undefined} />
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
              <TextField select label="Faculty or unit" value={form.unit} onChange={set("unit")}>
                <MenuItem value="">Whole university</MenuItem>
                {(units.data ?? []).map((u) => <MenuItem key={u.id} value={String(u.id)}>{u.name}</MenuItem>)}
              </TextField>
              <TextField label="Job title" value={form.title} onChange={set("title")} />
            </Stack>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
              <TextField select label="Role" value={form.role} onChange={set("role")}>
                <MenuItem value="">No role yet</MenuItem>
                {(roles.data ?? []).map((r) => <MenuItem key={r.id} value={String(r.id)}>{r.name}</MenuItem>)}
              </TextField>
              <TextField select label="Position" value={form.position} onChange={set("position")} disabled={!form.role}>
                <MenuItem value="member">Member</MenuItem>
                <MenuItem value="head">Head (e.g. Dean of the faculty)</MenuItem>
                <MenuItem value="assistant">Assistant</MenuItem>
                <MenuItem value="acting">Acting</MenuItem>
              </TextField>
            </Stack>
            <Box>
              <Typography variant="subtitle2">How they sign in</Typography>
              <RadioGroup value={form.signin} onChange={set("signin")}>
                <FormControlLabel value="password" control={<Radio />} label="Temporary password (shown once; they choose their own at first sign-in)" />
                <FormControlLabel value="google" control={<Radio />} disabled={!googleOn}
                  label={googleOn ? `Sign in with Google (${workspace} Workspace account)` : "Sign in with Google (turn it on in the setup wizard first)"} />
              </RadioGroup>
            </Box>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)}>Cancel</Button>
          <Button variant="contained" disabled={isLoading || !form.email} onClick={submit}>Enrol</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={!!handover} onClose={() => setHandover(null)} fullWidth maxWidth="xs">
        <DialogTitle>Enrolled: give these details to {handover?.name}</DialogTitle>
        <DialogContent>
          <Typography>Staff number: <b>{handover?.number}</b></Typography>
          <Typography>Staff portal: <b>{window.location.origin}/staff</b></Typography>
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
