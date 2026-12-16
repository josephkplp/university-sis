/**
 * Administrators: register staff (and other accounts) and look after their sign-in.
 *
 * Accounts are invite-only. A person signs in either with their university Google
 * Workspace account (only emails in the Workspace domain) or with a temporary password
 * that they must change at first sign-in. Students are registered through Admissions.
 */
import PersonAddIcon from "@mui/icons-material/PersonAdd";
import SearchIcon from "@mui/icons-material/Search";
import {
  Alert, Box, Button, Card, Chip, Dialog, DialogActions, DialogContent, DialogTitle, FormControlLabel, InputAdornment,
  MenuItem, Radio, RadioGroup, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography,
} from "@mui/material";
import { useState } from "react";
import {
  errorText, useAddAssignmentMutation, useAddUserMutation, useOrgUnitsQuery, useRolesQuery, useUpdateUserMutation,
  useUsersQuery,
} from "../api/api";
import type { SiteInfo, UserRow } from "../api/types";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";

/** A readable temporary password, e.g. "Kato-7342-Ruby". */
export function temporaryPassword(): string {
  const words = ["Nile", "Ruby", "Cedar", "Falcon", "Jade", "Lotus", "Maple", "Orbit", "Pearl", "Summit"];
  const pick = () => words[Math.floor(Math.random() * words.length)];
  return `${pick()}-${1000 + Math.floor(Math.random() * 9000)}-${pick()}`;
}

const EMPTY = { first_name: "", last_name: "", email: "", signin: "password", role: "", unit: "" };

export default function PeoplePage({ site }: { site?: SiteInfo }) {
  const toast = useToast();
  const users = useUsersQuery();
  const roles = useRolesQuery();
  const units = useOrgUnitsQuery();
  const [addUser, { isLoading: adding }] = useAddUserMutation();
  const [updateUser] = useUpdateUserMutation();
  const [addAssignment] = useAddAssignmentMutation();
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState(EMPTY);
  const [problem, setProblem] = useState<string | null>(null);
  const [handover, setHandover] = useState<{ email: string; password: string | null } | null>(null);
  const [query, setQuery] = useState("");

  const workspace = site?.google?.domain ?? "";
  const googleOn = Boolean(site?.google?.enabled && workspace);
  const set = (key: keyof typeof EMPTY) => (e: { target: { value: string } }) => setForm({ ...form, [key]: e.target.value });

  const register = async () => {
    setProblem(null);
    const email = form.email.trim().toLowerCase();
    if (form.signin === "google" && !email.endsWith(`@${workspace}`)) {
      return setProblem(`Google sign-in only accepts ${workspace} accounts. Use an @${workspace} email or a password.`);
    }
    const password = form.signin === "password" ? temporaryPassword() : null;
    const made = await addUser({ email, first_name: form.first_name.trim(), last_name: form.last_name.trim(), password });
    if ("error" in made) return setProblem(errorText(made.error));
    if (form.role) {
      const given = await addAssignment({
        user: made.data.id, role: Number(form.role), unit: form.unit ? Number(form.unit) : null, position: "member",
      });
      if ("error" in given) toast.show(`Account created, but the role was not given: ${errorText(given.error)}`, "error");
    }
    setOpen(false);
    setForm(EMPTY);
    setHandover({ email, password });
  };

  const resetPassword = async (user: UserRow) => {
    const password = temporaryPassword();
    const res = await updateUser({ id: user.id, password, is_active: true });
    if ("error" in res) return toast.show(errorText(res.error), "error");
    setHandover({ email: user.email, password });
  };

  const toggleActive = async (user: UserRow) => {
    const res = await updateUser({ id: user.id, is_active: !user.is_active });
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show(user.is_active ? `${user.email} can no longer sign in.` : `${user.email} can sign in again.`);
  };

  const shown = (users.data ?? []).filter((u) =>
    `${u.email} ${u.first_name} ${u.last_name}`.toLowerCase().includes(query.toLowerCase()));

  return (
    <Page
      title="People"
      subtitle="Register staff and give them a way to sign in. Students are registered through Admissions."
      actions={<Button variant="contained" startIcon={<PersonAddIcon />} onClick={() => setOpen(true)}>Register a person</Button>}
    >
      <TextField
        placeholder="Search by name or email" value={query} onChange={(e) => setQuery(e.target.value)} sx={{ mb: 2, maxWidth: 420 }}
        slotProps={{ input: { startAdornment: <InputAdornment position="start"><SearchIcon fontSize="small" /></InputAdornment> } }}
      />
      <Async loading={users.isLoading} error={users.error}>
        {shown.length ? (
          <Card><Box sx={{ overflowX: "auto" }}>
            <Table size="small">
              <TableHead><TableRow>
                <TableCell>Name</TableCell><TableCell>Email</TableCell><TableCell>Signs in with</TableCell>
                <TableCell>Status</TableCell><TableCell />
              </TableRow></TableHead>
              <TableBody>
                {shown.map((u) => (
                  <TableRow key={u.id} hover>
                    <TableCell>{`${u.first_name} ${u.last_name}`.trim() || "-"}</TableCell>
                    <TableCell>{u.email}</TableCell>
                    <TableCell>
                      {u.signin === "google" ? <Chip size="small" label="Google Workspace" color="info" variant="outlined" />
                        : <Chip size="small" label={u.must_change_password ? "Temporary password" : "Password"} variant="outlined" />}
                    </TableCell>
                    <TableCell>
                      <Chip size="small" label={u.is_active ? "Active" : "Disabled"} color={u.is_active ? "success" : "default"} />
                    </TableCell>
                    <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
                      <Button size="small" onClick={() => resetPassword(u)}>New password</Button>
                      <Button size="small" color={u.is_active ? "error" : "primary"} onClick={() => toggleActive(u)}>
                        {u.is_active ? "Disable" : "Enable"}
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Box></Card>
        ) : <Empty text="Nobody matches." />}
      </Async>

      <Dialog open={open} onClose={() => setOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Register a person</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 1 }}>
            {problem && <Alert severity="error">{problem}</Alert>}
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
              <TextField label="First name" value={form.first_name} onChange={set("first_name")} fullWidth />
              <TextField label="Last name" value={form.last_name} onChange={set("last_name")} fullWidth />
            </Stack>
            <TextField label="Email" type="email" value={form.email} onChange={set("email")}
              helperText={googleOn ? `For Google sign-in this must be their @${workspace} account.` : undefined} />
            <Box>
              <Typography variant="subtitle2">How they sign in</Typography>
              <RadioGroup value={form.signin} onChange={set("signin")}>
                <FormControlLabel value="password" control={<Radio />}
                  label="Temporary password (shown once; they choose their own at first sign-in)" />
                <FormControlLabel value="google" control={<Radio />} disabled={!googleOn}
                  label={googleOn ? `Sign in with Google (${workspace} Workspace account)` : "Sign in with Google (turn it on in the setup wizard first)"} />
              </RadioGroup>
            </Box>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
              <TextField select label="Role (optional)" value={form.role} onChange={set("role")} fullWidth>
                <MenuItem value="">No role yet</MenuItem>
                {(roles.data ?? []).map((r) => <MenuItem key={r.id} value={String(r.id)}>{r.name}</MenuItem>)}
              </TextField>
              <TextField select label="Where (unit)" value={form.unit} onChange={set("unit")} fullWidth disabled={!form.role}>
                <MenuItem value="">Whole university</MenuItem>
                {(units.data ?? []).map((u) => <MenuItem key={u.id} value={String(u.id)}>{u.name}</MenuItem>)}
              </TextField>
            </Stack>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)}>Cancel</Button>
          <Button variant="contained" disabled={adding || !form.email} onClick={register}>Register</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={!!handover} onClose={() => setHandover(null)} fullWidth maxWidth="xs">
        <DialogTitle>Give these details to the person</DialogTitle>
        <DialogContent>
          <Typography>Address: <b>{window.location.origin}</b></Typography>
          <Typography>Email: <b>{handover?.email}</b></Typography>
          {handover?.password
            ? <Typography>Temporary password: <b style={{ fontFamily: "monospace" }}>{handover.password}</b></Typography>
            : <Typography>They choose <b>Sign in with Google</b> and use their {workspace} account.</Typography>}
          {handover?.password && (
            <Alert severity="info" sx={{ mt: 2 }}>The password is shown only now. They must choose their own at first sign-in.</Alert>
          )}
        </DialogContent>
        <DialogActions><Button variant="contained" onClick={() => setHandover(null)}>Done</Button></DialogActions>
      </Dialog>
    </Page>
  );
}
