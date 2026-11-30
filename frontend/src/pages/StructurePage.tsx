/** Set-up: the university defines its own level names and builds its own tree. */
import { Alert, Box, Button, Card, CardContent, Chip, MenuItem, Stack, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { errorText, useAddLevelMutation, useAddProgrammeMutation, useAddUnitMutation, useOrgLevelsQuery, useOrgTreeQuery, useOrgUnitsQuery, useProgrammesQuery } from "../api/api";
import type { OrgUnit } from "../api/types";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { firstError, unitSchema } from "../lib/schemas";

function Node({ unit, depth }: { unit: OrgUnit; depth: number }) {
  return (
    <Box sx={{ ml: depth ? 2.5 : 0, borderLeft: depth ? "2px solid" : 0, borderColor: "divider", pl: depth ? 1.5 : 0, my: 0.75 }}>
      <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
        <Typography fontWeight={600}>{unit.name}</Typography>
        <Chip size="small" label={unit.level_name} />
        <Typography variant="caption" color="text.secondary">{unit.code}</Typography>
      </Stack>
      {unit.children?.map((c) => <Node key={c.id} unit={c} depth={depth + 1} />)}
    </Box>
  );
}

export default function StructurePage() {
  const toast = useToast();
  const levels = useOrgLevelsQuery();
  const tree = useOrgTreeQuery();
  const units = useOrgUnitsQuery();
  const programmes = useProgrammesQuery();
  const [addLevel] = useAddLevelMutation();
  const [addUnit] = useAddUnitMutation();
  const [addProgramme] = useAddProgrammeMutation();
  const [lvl, setLvl] = useState({ name: "", rank: "" });
  const [unit, setUnit] = useState({ name: "", code: "", level: "", parent: "" });
  const [prog, setProg] = useState({ name: "", code: "", unit: "" });

  const done = (res: { error?: unknown }, ok: string) =>
    toast.show(res.error ? errorText(res.error) : ok, res.error ? "error" : "success");

  return (
    <Page title="University structure" subtitle="Name your own levels (for example College, School, Department) and build your tree. Nothing here is fixed by the system.">
      <Stack direction={{ xs: "column", md: "row" }} spacing={3} alignItems="flex-start">
        <Card sx={{ flex: 1, width: "100%" }}><CardContent>
          <Typography variant="h6" sx={{ mb: 1 }}>The tree</Typography>
          <Async loading={tree.isLoading} error={tree.error}>
            {tree.data?.length ? tree.data.map((u) => <Node key={u.id} unit={u} depth={0} />) : <Empty text="No units yet. Add your first level, then your first unit." />}
          </Async>
        </CardContent></Card>

        <Stack spacing={3} sx={{ flex: 1, width: "100%" }}>
          <Card><CardContent>
            <Typography variant="h6" sx={{ mb: 1 }}>1 · Levels</Typography>
            <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap" sx={{ mb: 2 }}>
              {(levels.data ?? []).map((l) => <Chip key={l.id} label={`${l.rank}. ${l.name}`} />)}
            </Stack>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
              <TextField label="Level name" value={lvl.name} onChange={(e) => setLvl({ ...lvl, name: e.target.value })} />
              <TextField label="Rank" value={lvl.rank} onChange={(e) => setLvl({ ...lvl, rank: e.target.value })} helperText="1 = top" sx={{ maxWidth: 110 }} />
              <Button variant="contained" onClick={async () => { done(await addLevel({ name: lvl.name, rank: Number(lvl.rank) }), "Level added."); setLvl({ name: "", rank: "" }); }}>Add</Button>
            </Stack>
          </CardContent></Card>

          <Card><CardContent>
            <Typography variant="h6" sx={{ mb: 1 }}>2 · Units</Typography>
            <Stack spacing={1.5}>
              <TextField label="Name" value={unit.name} onChange={(e) => setUnit({ ...unit, name: e.target.value })} />
              <TextField label="Short code" value={unit.code} onChange={(e) => setUnit({ ...unit, code: e.target.value })} />
              <TextField select label="Level" value={unit.level} onChange={(e) => setUnit({ ...unit, level: e.target.value })}>
                {(levels.data ?? []).map((l) => <MenuItem key={l.id} value={l.id}>{l.name}</MenuItem>)}
              </TextField>
              <TextField select label="Sits under" value={unit.parent} onChange={(e) => setUnit({ ...unit, parent: e.target.value })} helperText="Leave empty for a top-level unit">
                <MenuItem value="">(top level)</MenuItem>
                {(units.data ?? []).map((u) => <MenuItem key={u.id} value={u.id}>{u.name}</MenuItem>)}
              </TextField>
              <Button variant="contained" onClick={async () => {
                const problem = firstError(unitSchema.safeParse(unit));
                if (problem) return toast.show(problem, "error");
                done(await addUnit({ name: unit.name, code: unit.code, level: Number(unit.level), parent: unit.parent ? Number(unit.parent) : null }), "Unit added.");
                setUnit({ name: "", code: "", level: "", parent: "" });
              }}>Add unit</Button>
            </Stack>
          </CardContent></Card>

          <Card><CardContent>
            <Typography variant="h6" sx={{ mb: 1 }}>3 · Programmes</Typography>
            {(programmes.data ?? []).map((p) => <Typography key={p.id} variant="body2">{p.code} · {p.name}</Typography>)}
            <Stack spacing={1.5} sx={{ mt: 2 }}>
              <TextField label="Programme name" value={prog.name} onChange={(e) => setProg({ ...prog, name: e.target.value })} />
              <TextField label="Code" value={prog.code} onChange={(e) => setProg({ ...prog, code: e.target.value })} />
              <TextField select label="Owned by" value={prog.unit} onChange={(e) => setProg({ ...prog, unit: e.target.value })}>
                {(units.data ?? []).map((u) => <MenuItem key={u.id} value={u.id}>{u.name}</MenuItem>)}
              </TextField>
              <Button variant="contained" onClick={async () => { done(await addProgramme({ ...prog, unit: Number(prog.unit) }), "Programme added."); setProg({ name: "", code: "", unit: "" }); }}>Add programme</Button>
            </Stack>
          </CardContent></Card>
          <Alert severity="info">A unit's level must be below its parent's level, so the tree always stays a proper hierarchy.</Alert>
        </Stack>
      </Stack>
    </Page>
  );
}
