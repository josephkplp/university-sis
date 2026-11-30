/** Set-up: define roles from permissions, then place people in the hierarchy. */
import { Box, Button, Card, CardContent, Checkbox, Chip, Dialog, DialogActions, DialogContent, DialogTitle, FormControlLabel, MenuItem, Stack, TextField, Typography } from "@mui/material";
import { useState } from "react";
import {
  errorText, useAddAssignmentMutation, useAddRoleMutation, useAssignmentsQuery, useOrgUnitsQuery,
  usePermissionCatalogueQuery, useRemoveAssignmentMutation, useRolesQuery, useUpdateRoleMutation, useUsersQuery,
} from "../api/api";
import type { Role } from "../api/types";
import { Async, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { humanise } from "../lib/format";

export default function RolesPage() {
  const toast = useToast();
  const roles = useRolesQuery();
  const catalogue = usePermissionCatalogueQuery();
  const assignments = useAssignmentsQuery();
  const units = useOrgUnitsQuery();
  const users = useUsersQuery();
  const [updateRole] = useUpdateRoleMutation();
  const [addRole] = useAddRoleMutation();
  const [addAssignment] = useAddAssignmentMutation();
  const [remove] = useRemoveAssignmentMutation();
  const [editing, setEditing] = useState<Role | null>(null);
  const [picked, setPicked] = useState<string[]>([]);
  const [newRole, setNewRole] = useState("");
  const [a, setA] = useState({ user: "", role: "", unit: "", position: "member", title: "" });

  const done = (res: { error?: unknown }, ok: string) => toast.show(res.error ? errorText(res.error) : ok, res.error ? "error" : "success");
  const toggle = (code: string) => setPicked((p) => (p.includes(code) ? p.filter((c) => c !== code) : [...p, code]));

  return (
    <Page title="Roles & people" subtitle="A role is a set of permissions your university chooses. Put people in a role at a unit and they act there and below it.">
      <Typography variant="h6" sx={{ mb: 1 }}>Roles</Typography>
      <Async loading={roles.isLoading} error={roles.error}>
        <Stack spacing={1.5} sx={{ mb: 2 }}>
          {(roles.data ?? []).map((r) => (
            <Card key={r.id}><CardContent sx={{ display: "flex", gap: 2, alignItems: "center", flexWrap: "wrap" }}>
              <Box sx={{ flex: 1, minWidth: 200 }}>
                <Typography fontWeight={600}>{r.name} {r.is_protected && <Chip size="small" label="protected" sx={{ ml: 1 }} />}</Typography>
                <Typography variant="body2" color="text.secondary">{r.permissions.length} permissions</Typography>
              </Box>
              {!r.is_protected && <Button onClick={() => { setEditing(r); setPicked(r.permissions); }}>Edit permissions</Button>}
            </CardContent></Card>
          ))}
        </Stack>
        <Stack direction="row" spacing={1} sx={{ mb: 4, maxWidth: 480 }}>
          <TextField label="New role name" value={newRole} onChange={(e) => setNewRole(e.target.value)} />
          <Button variant="outlined" onClick={async () => {
            const code = newRole.trim().toLowerCase().replace(/[^a-z0-9]+/g, "-");
            done(await addRole({ name: newRole.trim(), code, permissions: [] }), "Role created. Now choose its permissions.");
            setNewRole("");
          }}>Create</Button>
        </Stack>
      </Async>

      <Typography variant="h6" sx={{ mb: 1 }}>Who holds what, where</Typography>
      <Card sx={{ mb: 2 }}><CardContent>
        <Stack direction={{ xs: "column", md: "row" }} spacing={1.5}>
          <TextField select label="Person" value={a.user} onChange={(e) => setA({ ...a, user: e.target.value })}>
            {(users.data ?? []).map((u) => <MenuItem key={u.id} value={u.id}>{u.email}</MenuItem>)}
          </TextField>
          <TextField select label="Role" value={a.role} onChange={(e) => setA({ ...a, role: e.target.value })}>
            {(roles.data ?? []).map((r) => <MenuItem key={r.id} value={r.id}>{r.name}</MenuItem>)}
          </TextField>
          <TextField select label="Unit" value={a.unit} onChange={(e) => setA({ ...a, unit: e.target.value })}>
            <MenuItem value="">(whole university)</MenuItem>
            {(units.data ?? []).map((u) => <MenuItem key={u.id} value={u.id}>{u.name}</MenuItem>)}
          </TextField>
          <TextField select label="Position" value={a.position} onChange={(e) => setA({ ...a, position: e.target.value })}>
            {["head", "assistant", "acting", "member"].map((p) => <MenuItem key={p} value={p}>{humanise(p)}</MenuItem>)}
          </TextField>
          <Button variant="contained" onClick={async () => {
            done(await addAssignment({ user: Number(a.user), role: Number(a.role), unit: a.unit ? Number(a.unit) : null, position: a.position, title: a.title }), "Assigned.");
          }}>Assign</Button>
        </Stack>
      </CardContent></Card>
      <Stack spacing={1}>
        {(assignments.data ?? []).map((x) => (
          <Card key={x.id}><CardContent sx={{ py: 1.5, display: "flex", alignItems: "center", gap: 2, flexWrap: "wrap", "&:last-child": { pb: 1.5 } }}>
            <Typography sx={{ flex: 1, minWidth: 200 }}><b>{x.user_email}</b> · {x.role_name} · {x.unit_name ?? "whole university"} · {humanise(x.position)}</Typography>
            <Button size="small" color="error" onClick={async () => done(await remove(x.id), "Removed.")}>Remove</Button>
          </CardContent></Card>
        ))}
      </Stack>

      <Dialog open={!!editing} onClose={() => setEditing(null)} fullWidth maxWidth="sm">
        <DialogTitle>Permissions of {editing?.name}</DialogTitle>
        <DialogContent>
          <Stack>
            {(catalogue.data ?? []).map((p) => (
              <FormControlLabel key={p.code} control={<Checkbox checked={picked.includes(p.code)} onChange={() => toggle(p.code)} />}
                label={<Box><Typography variant="body2" fontWeight={600}>{p.code}</Typography><Typography variant="caption" color="text.secondary">{p.description}</Typography></Box>} sx={{ mb: 1 }} />
            ))}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditing(null)}>Cancel</Button>
          <Button variant="contained" onClick={async () => { if (editing) done(await updateRole({ id: editing.id, permissions: picked }), "Role updated."); setEditing(null); }}>Save</Button>
        </DialogActions>
      </Dialog>
    </Page>
  );
}
