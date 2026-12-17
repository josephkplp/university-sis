/** Student: graduation clearance, requests for transcripts/certificates with live tracking, and verifiable documents. */
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import HourglassEmptyIcon from "@mui/icons-material/HourglassEmpty";
import PrintIcon from "@mui/icons-material/Print";
import { Alert, Box, Button, Card, CardContent, Chip, Dialog, DialogActions, DialogContent, Divider, MenuItem, Stack, Step, StepLabel, Stepper, TextField, Typography } from "@mui/material";
import { QRCodeSVG } from "qrcode.react";
import { useState } from "react";
import { useAppSelector } from "../app/hooks";
import { errorText, useMeQuery, useMyClearanceQuery, useMyDocRequestsQuery, useCreateResultsStatementMutation, useMyDocumentsQuery, useRequestDocMutation, useSettingsQuery } from "../api/api";
import type { DocRequest, IssuedDoc } from "../api/types";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { when } from "../lib/format";

const KINDS = [
  { value: "transcript", label: "Official transcript" },
  { value: "certificate", label: "Degree certificate" },
  { value: "letter", label: "Letter of completion" },
];
const DELIVERY: Record<string, string> = { download: "Digital copy (verifiable online)", collect: "Collect from the registry", courier: "Courier to my address" };
const FLOW_COURIER = ["submitted", "approved", "dispatched", "completed"];
const FLOW_COLLECT = ["submitted", "approved", "ready", "completed"];
const FLOW_DIGITAL = ["submitted", "ready"];
const LABEL: Record<string, string> = { submitted: "Waiting for approval", approved: "Being prepared", ready: "Ready", dispatched: "Sent by courier", completed: "Completed" };

/** The link a QR code opens: the public verification page of this university. */
function verifyLink(code: string, university: string) {
  return `${window.location.origin}${import.meta.env.BASE_URL}verify/${code}?u=${encodeURIComponent(university)}`;
}

function Tracker({ r }: { r: DocRequest }) {
  if (r.status === "rejected") return <Alert severity="error">Rejected: {r.note || "no reason given"}</Alert>;
  const steps = r.delivery === "courier" ? FLOW_COURIER : r.delivery === "collect" ? FLOW_COLLECT : FLOW_DIGITAL;
  const at = Math.max(0, steps.indexOf(r.status));
  return (
    <>
      <Stepper activeStep={at} alternativeLabel sx={{ my: 2 }}>
        {steps.map((s) => <Step key={s} completed={steps.indexOf(s) < at || r.status === "completed"}><StepLabel>{LABEL[s]}</StepLabel></Step>)}
      </Stepper>
      {r.tracking_ref && <Typography variant="body2">Courier tracking reference: <b>{r.tracking_ref}</b></Typography>}
      <Stack spacing={0.25} sx={{ mt: 1 }}>
        {r.events.map((e, i) => <Typography key={i} variant="caption" color="text.secondary">{when(e.at)} · {LABEL[e.status] ?? e.status}{e.note ? ` · ${e.note}` : ""}</Typography>)}
      </Stack>
    </>
  );
}

function PrintView({ doc, name, onClose }: { doc: IssuedDoc; name: string; onClose: () => void }) {
  const key = useAppSelector((s) => s.auth.university);
  const t = doc.snapshot.transcript;
  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="md">
      <DialogContent id="printable">
        <Stack direction={{ xs: "column-reverse", sm: "row" }} justifyContent="space-between" alignItems={{ xs: "center", sm: "flex-start" }} spacing={2}>
          <Box>
            <Typography variant="overline" color="text.secondary">{name}</Typography>
            <Typography variant="h4">{doc.kind_label}</Typography>
            {doc.snapshot.rendered ? (
              <>
                <Typography sx={{ mt: 2, whiteSpace: "pre-wrap" }}>{doc.snapshot.rendered.text}</Typography>
                {doc.snapshot.rendered.signatory && <Typography sx={{ mt: 4, borderTop: 1, display: "inline-block", pt: 0.5 }}>{doc.snapshot.rendered.signatory}</Typography>}
                {doc.snapshot.rendered.footer && <Typography variant="caption" display="block" color="text.secondary" sx={{ mt: 2 }}>{doc.snapshot.rendered.footer}</Typography>}
              </>
            ) : (<>
            <Typography sx={{ mt: 1 }}>This is to certify that</Typography>
            <Typography variant="h5" sx={{ my: 0.5 }}>{doc.snapshot.name}</Typography>
            <Typography>{doc.snapshot.student_number} · {doc.snapshot.programme}</Typography>
            <Typography sx={{ mt: 1 }}>CGPA <b>{doc.snapshot.cgpa}</b> · {doc.snapshot.credits_earned} credits{doc.snapshot.classification ? ` · ${doc.snapshot.classification}` : ""}</Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>Issued {doc.snapshot.issued_on}</Typography>
            </>)}
            {doc.revoked && <Alert severity="error" sx={{ mt: 1 }}>Withdrawn: {doc.revoked_reason}</Alert>}
          </Box>
          <Box sx={{ textAlign: "center" }}>
            <QRCodeSVG value={verifyLink(doc.code, key)} size={112} />
            <Typography variant="caption" display="block">Scan to verify</Typography>
            <Typography variant="caption" sx={{ fontFamily: "monospace" }}>{doc.printed_code}</Typography>
          </Box>
        </Stack>
        {t && (
          <Box sx={{ mt: 3 }}>
            <Divider sx={{ mb: 2 }} />
            {t.terms.map((term) => (
              <Box key={term.term} sx={{ mb: 2 }}>
                <Typography variant="subtitle2">{term.term} · GPA {term.gpa}</Typography>
                {term.courses.map((c) => (
                  <Typography key={`${c.course_code}${c.total}`} variant="body2">{c.course_code} {c.course_title} · {c.credits} cr · {c.total} · <b>{c.letter}</b>{c.counted ? "" : " (not counted)"}</Typography>
                ))}
              </Box>
            ))}
          </Box>
        )}
      </DialogContent>
      <DialogActions><Button onClick={onClose}>Close</Button><Button variant="contained" startIcon={<PrintIcon />} onClick={() => window.print()}>Print / save as PDF</Button></DialogActions>
    </Dialog>
  );
}

export default function DocumentsPage() {
  const toast = useToast();
  const { data: me } = useMeQuery();
  const clearance = useMyClearanceQuery();
  const requests = useMyDocRequestsQuery();
  const docs = useMyDocumentsQuery();
  const { data: settings } = useSettingsQuery();
  const [request, { isLoading }] = useRequestDocMutation();
  const [makeStatement, statement] = useCreateResultsStatementMutation();
  const [form, setForm] = useState({ kind: "transcript", delivery: "download", address: "" });
  const [view, setView] = useState<IssuedDoc | null>(null);
  const options = (settings?.["documents.delivery_options"]?.value as string[] | undefined) ?? ["download", "collect", "courier"];
  const info = clearance.data;

  const send = async () => {
    const res = await request({ ...form, address: form.delivery === "courier" ? form.address : "" });
    toast.show("error" in res ? errorText(res.error) : "Request sent. You can follow every step below.", "error" in res ? "error" : "success");
  };

  const getStatement = async () => {
    const res = await makeStatement();
    if ("error" in res) toast.show(errorText(res.error), "error");
    else setView(res.data);
  };

  return (
    <Page title="Documents" subtitle="Request a transcript or certificate, see exactly what is holding it, and follow it until it reaches you.">
      <Async loading={clearance.isLoading} error={clearance.error}>
        {info && (
          <Card sx={{ mb: 3 }}><CardContent>
            <Typography variant="h6" sx={{ mb: 1 }}>Graduation clearance</Typography>
            <Stack spacing={1}>
              {info.clearance.items.map((i) => (
                <Stack key={i.code} direction="row" spacing={1.5} alignItems="flex-start">
                  {i.cleared ? <CheckCircleIcon color="success" /> : <HourglassEmptyIcon color="warning" />}
                  <Box>
                    <Typography sx={{ fontWeight: 600 }}>{i.name} {i.auto && <Chip size="small" variant="outlined" label="automatic" sx={{ ml: 0.5 }} />}</Typography>
                    <Typography variant="body2" color="text.secondary">
                      {i.cleared ? "Cleared" : `Not cleared yet${i.office ? ` · with the ${i.office}` : ""}`}{i.note ? ` · ${i.note}` : ""}
                    </Typography>
                  </Box>
                </Stack>
              ))}
            </Stack>
            <Divider sx={{ my: 2 }} />
            <Typography variant="body2">
              Credits earned <b>{info.eligibility.earned_credits}</b>{info.eligibility.required_credits ? ` of ${info.eligibility.required_credits}` : ""} · CGPA <b>{info.eligibility.cgpa}</b>
              {Number(info.eligibility.min_cgpa) ? ` (minimum ${info.eligibility.min_cgpa})` : ""} ·{" "}
              {info.eligibility.eligible ? <b>meets the graduation rules</b> : <b>does not yet meet the graduation rules</b>}
            </Typography>
          </CardContent></Card>
        )}
      </Async>

      {settings?.["documents.results_statement"]?.value !== false && (
        <Card sx={{ mb: 3 }}><CardContent>
          <Typography variant="h6">Statement of results for employers</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ my: 1 }}>
            Still studying? Get your approved results to date as a document with a QR code and a code that an employer can check online. It is issued at once and needs no approval.
          </Typography>
          <Button variant="contained" onClick={getStatement} disabled={statement.isLoading}>Get my statement of results</Button>
        </CardContent></Card>
      )}

      <Card sx={{ mb: 3 }}><CardContent>
        <Typography variant="h6" sx={{ mb: 2 }}>Request a document</Typography>
        <Stack spacing={2} sx={{ maxWidth: 520 }}>
          <TextField select label="Document" value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
            {KINDS.map((k) => <MenuItem key={k.value} value={k.value}>{k.label}</MenuItem>)}
          </TextField>
          <TextField select label="How do you want to receive it?" value={form.delivery} onChange={(e) => setForm({ ...form, delivery: e.target.value })}>
            {options.map((o) => <MenuItem key={o} value={o}>{DELIVERY[o]}</MenuItem>)}
          </TextField>
          {form.delivery === "courier" && <TextField label="Delivery address" multiline minRows={2} value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} helperText="Include the country and a phone number." />}
          <Button variant="contained" onClick={send} disabled={isLoading} sx={{ alignSelf: "flex-start" }}>Send request</Button>
        </Stack>
      </CardContent></Card>

      <Typography variant="h6" sx={{ mb: 1 }}>My requests</Typography>
      <Async loading={requests.isLoading} error={requests.error}>
        {requests.data?.length ? (
          <Stack spacing={2} sx={{ mb: 3 }}>
            {requests.data.map((r) => (
              <Card key={r.id}><CardContent>
                <Stack direction="row" justifyContent="space-between" flexWrap="wrap" spacing={1}>
                  <Typography sx={{ fontWeight: 600 }}>{r.kind_label}</Typography>
                  <Typography variant="body2" color="text.secondary">{DELIVERY[r.delivery]} · {when(r.created_at)}</Typography>
                </Stack>
                <Tracker r={r} />
                {r.document && <Button sx={{ mt: 1 }} onClick={() => setView(r.document)}>Open the document</Button>}
              </CardContent></Card>
            ))}
          </Stack>
        ) : <Empty text="You have not requested any document yet." />}
      </Async>

      <Typography variant="h6" sx={{ mb: 1 }}>My verifiable documents</Typography>
      <Async loading={docs.isLoading} error={docs.error}>
        {docs.data?.length ? (
          <Stack spacing={1}>
            {docs.data.map((d) => (
              <Card key={d.id}><CardContent sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 1 }}>
                <Box><Typography sx={{ fontWeight: 600 }}>{d.kind_label}</Typography><Typography variant="body2" color="text.secondary">Code {d.printed_code} · issued {d.snapshot.issued_on}</Typography></Box>
                <Button onClick={() => setView(d)}>Open / print</Button>
              </CardContent></Card>
            ))}
          </Stack>
        ) : <Empty text="Documents appear here once they are approved." />}
      </Async>
      {view && me && <PrintView doc={view} name={me.university} onClose={() => setView(null)} />}
    </Page>
  );
}
