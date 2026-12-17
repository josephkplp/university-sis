/** Registrar: design the wording of each official document once; issuing then follows these rules automatically. */
import { Alert, Box, Button, Card, CardContent, FormControlLabel, Stack, Switch, Tab, Tabs, TextField, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import { errorText, useDocumentPreviewQuery, useSaveSettingsMutation, useSettingsQuery } from "../api/api";
import { Async, Page } from "../components/Page";
import { useToast } from "../components/Toast";

const KINDS = [
  { kind: "certificate", label: "Certificate" },
  { kind: "transcript", label: "Transcript" },
  { kind: "letter", label: "Letter of completion" },
  { kind: "results", label: "Statement of results" },
];
const FIELDS = "{name} {student_number} {programme} {cgpa} {classification} {credits} {issued_on} {university} {signatory} {code}";

export default function TemplatesPage() {
  const toast = useToast();
  const settings = useSettingsQuery();
  const [save, { isLoading }] = useSaveSettingsMutation();
  const [tab, setTab] = useState("certificate");
  const [draft, setDraft] = useState<Record<string, string>>({});
  const [auto, setAuto] = useState(false);
  const preview = useDocumentPreviewQuery(tab);

  useEffect(() => {
    if (!settings.data) return;
    const get = (k: string) => String(settings.data?.[k]?.value ?? "");
    setDraft({
      certificate: get("documents.certificate_text"), transcript: get("documents.transcript_text"),
      letter: get("documents.letter_text"), results: get("documents.results_text"),
      signatory_name: get("documents.signatory_name"), signatory_title: get("documents.signatory_title"), footer: get("documents.footer"),
    });
    setAuto(Boolean(settings.data["documents.auto_issue"]?.value));
  }, [settings.data]);

  const submit = async () => {
    const res = await save({
      "documents.certificate_text": draft.certificate, "documents.transcript_text": draft.transcript,
      "documents.letter_text": draft.letter, "documents.results_text": draft.results,
      "documents.signatory_name": draft.signatory_name, "documents.signatory_title": draft.signatory_title,
      "documents.footer": draft.footer, "documents.auto_issue": auto,
    });
    toast.show("error" in res ? errorText(res.error) : "Templates saved. New documents will use them.", "error" in res ? "error" : "success");
    if (!("error" in res)) preview.refetch();
  };
  const set = (k: string) => (e: { target: { value: string } }) => setDraft({ ...draft, [k]: e.target.value });

  return (
    <Page title="Document templates" subtitle="Write the wording once. Every certificate, transcript and letter is then produced from it, with the student's own facts filled in.">
      <Async loading={settings.isLoading} error={settings.error}>
        <Stack spacing={2}>
          <Card><CardContent>
            <Tabs value={tab} onChange={(_, v) => setTab(v)} variant="scrollable" sx={{ mb: 2 }}>
              {KINDS.map((k) => <Tab key={k.kind} value={k.kind} label={k.label} />)}
            </Tabs>
            <TextField label="Wording" multiline minRows={6} fullWidth value={draft[tab] ?? ""} onChange={set(tab)}
              helperText={`Fields you can use: ${FIELDS}`} />
            <Typography variant="subtitle2" sx={{ mt: 3 }}>Preview with a sample student (saved wording)</Typography>
            <Box sx={{ whiteSpace: "pre-wrap", p: 2, mt: 1, border: 1, borderColor: "divider", borderRadius: 2, fontSize: 14 }}>
              {preview.data?.text}
              {preview.data?.signatory && <Typography sx={{ mt: 3 }}>{preview.data.signatory}</Typography>}
              {preview.data?.footer && <Typography variant="caption" display="block" color="text.secondary">{preview.data.footer}</Typography>}
            </Box>
          </CardContent></Card>
          <Card><CardContent>
            <Stack spacing={2}>
              <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
                <TextField label="Signatory name" fullWidth value={draft.signatory_name ?? ""} onChange={set("signatory_name")} />
                <TextField label="Signatory title" fullWidth value={draft.signatory_title ?? ""} onChange={set("signatory_title")} />
              </Stack>
              <TextField label="Footer line" fullWidth value={draft.footer ?? ""} onChange={set("footer")} />
              <FormControlLabel control={<Switch checked={auto} onChange={(e) => setAuto(e.target.checked)} />}
                label="Issue automatically when the student is eligible and cleared (no approval step)" />
              {auto && <Alert severity="info">Requests are issued at once. Eligibility, clearance and fees rules still apply. Revoking a document stays possible.</Alert>}
              <Button variant="contained" disabled={isLoading} onClick={submit} sx={{ alignSelf: "flex-start" }}>Save templates</Button>
            </Stack>
          </CardContent></Card>
        </Stack>
      </Async>
    </Page>
  );
}
