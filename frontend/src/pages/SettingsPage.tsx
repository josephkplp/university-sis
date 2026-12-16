/** Set-up: the rules each university decides for itself. */
import { Button, Card, CardContent, FormControlLabel, MenuItem, Stack, Switch, TextField, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import { errorText, useSaveSettingsMutation, useSettingsQuery } from "../api/api";
import { Async, Page } from "../components/Page";
import { useToast } from "../components/Toast";

type Values = Record<string, unknown>;

/** Show list values as comma text and parse them back on save. */
/** Settings that are a fixed choice rather than free text. */
const CHOICES: Record<string, { value: string; label: string }[]> = {
  "academics.term_system": [{ value: "semester", label: "Semesters (2 per year)" }, { value: "trimester", label: "Trimesters (3 per year)" }],
  "registration.mode": [
    { value: "self", label: "Students register themselves" },
    { value: "request", label: "Students ask; the coordinator accepts or rejects" },
    { value: "assigned", label: "The coordinator assigns the term's courses; students accept" },
  ],
  "grading.retake_policy": [{ value: "latest", label: "Latest attempt" }, { value: "best", label: "Best attempt" }, { value: "all", label: "Every attempt" }],
};

const toText = (v: unknown) => (Array.isArray(v) ? v.join(", ") : String(v));

export default function SettingsPage() {
  const toast = useToast();
  const { data, isLoading, error } = useSettingsQuery();
  const [save, { isLoading: saving }] = useSaveSettingsMutation();
  const [values, setValues] = useState<Values>({});
  useEffect(() => { if (data) setValues(Object.fromEntries(Object.entries(data).map(([k, v]) => [k, v.value]))); }, [data]);

  const submit = async () => {
    const body: Values = {};
    for (const [key, info] of Object.entries(data ?? {})) {
      const v = values[key];
      if (typeof info.default === "boolean") body[key] = Boolean(v);
      else if (typeof info.default === "number") body[key] = Number(v);
      else if (Array.isArray(info.default)) body[key] = String(v).split(",").map((s) => s.trim()).filter(Boolean);
      else body[key] = v;
    }
    const res = await save(body);
    toast.show("error" in res ? errorText(res.error) : "Rules saved.", "error" in res ? "error" : "success");
  };

  return (
    <Page title="University rules" subtitle="These are your decisions. The system only enforces them.">
      <Async loading={isLoading} error={error}>
        <Card><CardContent>
          <Stack spacing={3}>
            {Object.entries(data ?? {}).map(([key, info]) => (
              <Stack key={key} spacing={0.5}>
                {typeof info.default === "boolean" ? (
                  <FormControlLabel control={<Switch checked={Boolean(values[key])} onChange={(e) => setValues({ ...values, [key]: e.target.checked })} />} label={info.description} />
                ) : CHOICES[key] ? (
                  <TextField select label={info.description} value={String(values[key] ?? "")} onChange={(e) => setValues({ ...values, [key]: e.target.value })}
                    helperText={key === "academics.term_system" ? "Terms are numbered 1-2 (semesters) or 1-3 (trimesters). CGPA is worked out across all terms." : undefined}>
                    {CHOICES[key].map((c) => <MenuItem key={c.value} value={c.value}>{c.label}</MenuItem>)}
                  </TextField>
                ) : (
                  <TextField label={info.description} value={toText(values[key] ?? "")} onChange={(e) => setValues({ ...values, [key]: e.target.value })}
                    helperText={`Default: ${toText(info.default)} · ${key}`} />
                )}
              </Stack>
            ))}
            <Typography variant="caption" color="text.secondary">List values are separated by commas. Student number format uses {"{year}"}, {"{programme}"} and {"{seq:04d}"}.</Typography>
            <Button variant="contained" onClick={submit} disabled={saving} sx={{ alignSelf: "flex-start" }}>Save rules</Button>
          </Stack>
        </CardContent></Card>
      </Async>
    </Page>
  );
}
