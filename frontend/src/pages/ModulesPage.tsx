/** Administrator: choose which parts of the system the university uses, and add more later. */
import { Alert, Box, Button, Card, CardContent, Chip, Stack, Switch, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import { errorText, useModulesQuery, useSaveModulesMutation } from "../api/api";
import { Async, Page } from "../components/Page";
import { useToast } from "../components/Toast";

export default function ModulesPage() {
  const toast = useToast();
  const { data, isLoading, error } = useModulesQuery();
  const [save, { isLoading: saving }] = useSaveModulesMutation();
  const [on, setOn] = useState<string[]>([]);
  useEffect(() => { if (data) setOn(data.filter((m) => m.enabled).map((m) => m.key)); }, [data]);

  const toggle = (key: string, value: boolean) => {
    let next = value ? [...on, key] : on.filter((k) => k !== key);
    if (value) next = [...new Set([...next, ...(data?.find((m) => m.key === key)?.requires ?? [])])];
    else next = next.filter((k) => !(data?.find((m) => m.key === k)?.requires ?? []).includes(key));
    setOn(next);
  };
  const submit = async () => {
    const res = await save(on);
    toast.show("error" in res ? errorText(res.error) : "Modules saved.", "error" in res ? "error" : "success");
  };

  return (
    <Page title="Modules" subtitle="Use only the parts you need. Anything you already run well elsewhere can stay as it is, and you can switch more on whenever you are ready.">
      <Async loading={isLoading} error={error}>
        <Alert severity="info" sx={{ mb: 2 }}>People, structure, roles, rules and approvals are always on. Switching a part off hides it and closes its API; nothing is deleted, and switching it back on restores it.</Alert>
        <Stack spacing={1.5}>
          {data?.map((m) => (
            <Card key={m.key}><CardContent sx={{ display: "flex", gap: 2, alignItems: "center" }}>
              <Box sx={{ flex: 1 }}>
                <Typography variant="h6">{m.name}</Typography>
                <Typography variant="body2" color="text.secondary">{m.description}</Typography>
                {m.requires.length > 0 && (
                  <Chip size="small" variant="outlined" sx={{ mt: 0.5 }} label={`Needs ${m.requires.map((r) => data.find((x) => x.key === r)?.name).join(", ")}`} />
                )}
              </Box>
              <Switch checked={on.includes(m.key)} onChange={(e) => toggle(m.key, e.target.checked)} inputProps={{ "aria-label": m.name }} />
            </CardContent></Card>
          ))}
        </Stack>
        {data?.find((m) => m.key === "admissions") && on.includes("admissions") && (
          <Alert severity="success" sx={{ mt: 2 }}>Already have an admission portal that works? Keep it. Create an <b>Admission portal</b> key under Payment channels and your portal can report each applicant here, so they are tracked from application to student number.</Alert>
        )}
        <Button variant="contained" onClick={submit} disabled={saving} sx={{ mt: 2 }}>Save modules</Button>
      </Async>
    </Page>
  );
}
