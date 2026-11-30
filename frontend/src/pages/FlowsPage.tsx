/** Set-up: who must approve each kind of action, in what order. */
import AddIcon from "@mui/icons-material/Add";
import DeleteIcon from "@mui/icons-material/Delete";
import { Button, Card, CardContent, IconButton, MenuItem, Stack, Switch, TextField, Typography, FormControlLabel } from "@mui/material";
import { useState } from "react";
import { errorText, useFlowsQuery, useRolesQuery, useSaveFlowMutation } from "../api/api";
import type { Flow } from "../api/types";
import { Async, Page } from "../components/Page";
import { useToast } from "../components/Toast";

function FlowCard({ flow }: { flow: Flow }) {
  const toast = useToast();
  const roles = useRolesQuery();
  const [save, { isLoading }] = useSaveFlowMutation();
  const [draft, setDraft] = useState<Flow>(flow);

  const setStep = (i: number, role: number) =>
    setDraft({ ...draft, steps: draft.steps.map((s, k) => (k === i ? { ...s, role } : s)) });
  const renumber = (steps: Flow["steps"]) => steps.map((s, i) => ({ ...s, order: i + 1 }));

  const submit = async () => {
    const res = await save({ ...draft, steps: renumber(draft.steps).map(({ order, role, label }) => ({ order, role, label })) });
    toast.show("error" in res ? errorText(res.error) : "Chain saved.", "error" in res ? "error" : "success");
  };

  return (
    <Card><CardContent>
      <Stack direction="row" justifyContent="space-between" alignItems="center" flexWrap="wrap">
        <Typography variant="h6">{flow.name}</Typography>
        <FormControlLabel control={<Switch checked={draft.is_active} onChange={(e) => setDraft({ ...draft, is_active: e.target.checked })} />} label="Active" />
      </Stack>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Each step is done by the holder of the role at the unit concerned (or above it). Nobody can approve their own request or two steps of one request.
      </Typography>
      <Stack spacing={1.5}>
        {draft.steps.map((s, i) => (
          <Stack key={i} direction="row" spacing={1} alignItems="center">
            <Typography sx={{ width: 24 }}>{i + 1}.</Typography>
            <TextField select label="Approved by" value={s.role} onChange={(e) => setStep(i, Number(e.target.value))}>
              {(roles.data ?? []).map((r) => <MenuItem key={r.id} value={r.id}>{r.name}</MenuItem>)}
            </TextField>
            <IconButton aria-label="Remove step" onClick={() => setDraft({ ...draft, steps: renumber(draft.steps.filter((_, k) => k !== i)) })}><DeleteIcon /></IconButton>
          </Stack>
        ))}
        <Stack direction="row" spacing={1}>
          <Button startIcon={<AddIcon />} onClick={() => roles.data?.[0] && setDraft({ ...draft, steps: [...draft.steps, { order: draft.steps.length + 1, role: roles.data[0].id, label: "" }] })}>Add step</Button>
          <Button variant="contained" onClick={submit} disabled={isLoading}>Save</Button>
        </Stack>
      </Stack>
    </CardContent></Card>
  );
}

export default function FlowsPage() {
  const { data, isLoading, error } = useFlowsQuery();
  return (
    <Page title="Approval chains" subtitle="Your university decides who approves what, and in what order.">
      <Async loading={isLoading} error={error}>
        <Stack spacing={2}>{data?.map((f) => <FlowCard key={`${f.id}-${f.steps.length}`} flow={f} />)}</Stack>
      </Async>
    </Page>
  );
}
