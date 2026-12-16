/**
 * First-run setup wizard. The server describes every step (questions, notes,
 * whether it applies); this screen draws whatever it is given. A question with
 * `show_if` appears only when an earlier answer matches, and a step the server
 * marks as not applying is skipped with its reason, so each answer sends the
 * setup in its own direction.
 */
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import {
  Alert, Box, Button, Card, CardContent, Chip, FormControlLabel, LinearProgress, Radio, RadioGroup, Stack, Step,
  StepButton, Stepper, Switch, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography, useMediaQuery,
} from "@mui/material";
import { useTheme } from "@mui/material/styles";
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAppDispatch } from "../app/hooks";
import {
  api, errorText, useFinishSetupMutation, useReopenSetupMutation, useSaveSetupStepMutation, useSetupDnsQuery, useSetupQuery,
} from "../api/api";
import type { DnsCheck, SetupQuestion, SetupState, SetupStep } from "../api/types";
import { isVisible, type Answers } from "../lib/setup";
import { Async, Page } from "../components/Page";
import { useToast } from "../components/Toast";

const LATER = "sis.setup.later";

/** True when the administrator chose "do this later" in this browser session. */
export function setupPostponed(): boolean {
  try { return sessionStorage.getItem(LATER) === "1"; } catch { return false; }
}

function Question({ q, value, onChange }: { q: SetupQuestion; value: unknown; onChange: (v: unknown) => void }) {
  if (q.type === "choice") {
    return (
      <Box>
        <Typography fontWeight={600} sx={{ mb: 0.5 }}>{q.label}</Typography>
        <RadioGroup value={value ?? ""} onChange={(e) => onChange(e.target.value)}>
          {q.options?.map((o) => (
            <FormControlLabel key={o.value} value={o.value} control={<Radio />} sx={{ alignItems: "flex-start", my: 0.25 }}
              label={<Box sx={{ pt: 1 }}><Typography>{o.label}</Typography>{o.help && <Typography variant="caption" color="text.secondary">{o.help}</Typography>}</Box>} />
          ))}
        </RadioGroup>
      </Box>
    );
  }
  if (q.type === "boolean") {
    return <FormControlLabel control={<Switch checked={Boolean(value)} onChange={(e) => onChange(e.target.checked)} />} label={q.label} />;
  }
  if (q.type === "lines") {
    const text = Array.isArray(value) ? value.join("\n") : String(value ?? "");
    return <TextField label={q.label} helperText={q.help} multiline minRows={4} value={text}
      onChange={(e) => onChange(e.target.value.split("\n"))} />;
  }
  return (
    <TextField label={q.label} helperText={q.help} value={value ?? ""}
      type={q.type === "number" ? "number" : q.type === "date" ? "date" : "text"}
      slotProps={q.type === "date" ? { inputLabel: { shrink: true } } : q.type === "number" ? { htmlInput: { min: q.min, max: q.max } } : undefined}
      onChange={(e) => onChange(q.type === "number" ? (e.target.value === "" ? "" : Number(e.target.value)) : e.target.value)} />
  );
}

const DNS_TEXT: Record<DnsCheck["status"], [string, "success" | "warning" | "info" | "error"]> = {
  ok: ["Points here. Ready.", "success"],
  missing: ["Not found yet. Add the record; changes can take up to a few hours.", "warning"],
  elsewhere: ["Points to another server. Change the record to the value shown.", "error"],
  unknown: ["Resolves, but this server does not know its own address to compare.", "info"],
};

function DnsRecords({ step }: { step: SetupStep }) {
  const [checking, setChecking] = useState(false);
  const dns = useSetupDnsQuery(undefined, { skip: !checking });
  if (!step.records?.length) return null;
  return (
    <Box>
      <Typography fontWeight={600} sx={{ mb: 1 }}>DNS record for your ICT team</Typography>
      <Table size="small" sx={{ mb: 1 }}>
        <TableHead><TableRow><TableCell>Type</TableCell><TableCell>Name</TableCell><TableCell>Value</TableCell></TableRow></TableHead>
        <TableBody>
          {step.records.map((r) => (
            <TableRow key={r.name}><TableCell>{r.type}</TableCell><TableCell>{r.name}</TableCell><TableCell sx={{ wordBreak: "break-all" }}>{r.value}</TableCell></TableRow>
          ))}
        </TableBody>
      </Table>
      <Button size="small" onClick={() => (checking ? dns.refetch() : setChecking(true))} disabled={dns.isFetching}>Check the address now</Button>
      {dns.isFetching && <LinearProgress sx={{ mt: 1 }} />}
      {dns.data?.map((d) => (
        <Alert key={d.domain} severity={DNS_TEXT[d.status][1]} sx={{ mt: 1 }}>
          <b>{d.domain}</b>: {DNS_TEXT[d.status][0]} {d.found.length > 0 && `(now: ${d.found.join(", ")})`}
        </Alert>
      ))}
    </Box>
  );
}

function StepCard({ step, state, onSaved }: { step: SetupStep; state: SetupState; onSaved: () => void }) {
  const toast = useToast();
  const [answers, setAnswers] = useState<Answers>(step.answers);
  const [save, { isLoading }] = useSaveSetupStepMutation();
  useEffect(() => setAnswers(step.answers), [step]);
  const visible = step.questions.filter((q) => isVisible(q, step.key, answers, state));

  const submit = async () => {
    const res = await save({ key: step.key, answers });
    if ("error" in res) return toast.show(errorText(res.error), "error");
    toast.show(`${step.title}: saved.`);
    onSaved();
  };

  return (
    <Card><CardContent sx={{ p: { xs: 2.5, sm: 4 } }}>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 0.5 }}>
        <Typography variant="h5" component="h2">{step.title}</Typography>
        {step.done && <Chip size="small" color="success" icon={<CheckCircleIcon />} label="Done" />}
      </Stack>
      <Typography color="text.secondary" sx={{ mb: 2 }}>{step.intro}</Typography>
      {!step.applies ? (
        <Stack spacing={2}>
          <Alert severity="info">{step.skip_reason}</Alert>
          <Button variant="contained" onClick={onSaved} sx={{ alignSelf: "flex-start" }}>Continue</Button>
        </Stack>
      ) : (
        <Stack spacing={2.5}>
          {step.notes.length > 0 && (
            <Alert severity="info" icon={false}>
              <Box component="ul" sx={{ m: 0, pl: 2 }}>{step.notes.map((n) => <li key={n}>{n}</li>)}</Box>
            </Alert>
          )}
          <DnsRecords step={step} />
          {visible.map((q) => (
            <Question key={q.key} q={q} value={answers[q.key]} onChange={(v) => setAnswers({ ...answers, [q.key]: v })} />
          ))}
          <Button variant="contained" size="large" onClick={submit} disabled={isLoading} sx={{ alignSelf: "flex-start" }}>
            {isLoading ? "Saving…" : visible.length ? "Save and continue" : "Continue"}
          </Button>
        </Stack>
      )}
    </CardContent></Card>
  );
}

export default function SetupPage() {
  const toast = useToast();
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const theme = useTheme();
  const wide = useMediaQuery(theme.breakpoints.up("md"));
  const { data, isLoading, error } = useSetupQuery();
  const [finish, { isLoading: finishing }] = useFinishSetupMutation();
  const [reopen] = useReopenSetupMutation();
  const steps = useMemo(() => data?.steps ?? [], [data]);
  const firstOpen = steps.findIndex((s) => s.applies && !s.done);
  const [active, setActive] = useState<number | null>(null);
  const current = active ?? (firstOpen === -1 ? steps.length : firstOpen);

  const later = () => {
    try { sessionStorage.setItem(LATER, "1"); } catch { /* the wizard will simply open again */ }
    navigate("/");
  };
  const done = async () => {
    const res = await finish();
    if ("error" in res) return toast.show(errorText(res.error), "error");
    toast.show("Setup complete. Welcome!");
    // Update the cached profile now, so the home page does not send us back here.
    dispatch(api.util.updateQueryData("me", undefined, (me) => { me.setup_complete = true; }));
    navigate("/");
  };

  return (
    <Page title="Set up your university"
      subtitle="A few questions, one at a time. Each answer configures the system, and you can change everything later."
      actions={!data?.completed && <Button onClick={later}>Do this later</Button>}>
      <Async loading={isLoading} error={error}>
        {data && (
          <>
            <Chip sx={{ mb: 2 }} label={data.mode === "onprem" ? "On-premise: your own server" : "Hosted by the University SIS team"} />
            <Stepper nonLinear activeStep={current} orientation={wide ? "horizontal" : "vertical"} alternativeLabel={wide} sx={{ mb: 3 }}>
              {steps.map((s, i) => (
                <Step key={s.key} completed={s.done || !s.applies}>
                  <StepButton onClick={() => setActive(i)}>{s.title}</StepButton>
                </Step>
              ))}
              <Step completed={data.completed}><StepButton onClick={() => setActive(steps.length)}>Review</StepButton></Step>
            </Stepper>
            {current < steps.length ? (
              <StepCard key={steps[current].key} step={steps[current]} state={data} onSaved={() => setActive(current + 1)} />
            ) : (
              <Card><CardContent sx={{ p: { xs: 2.5, sm: 4 } }}>
                <Typography variant="h5" component="h2" sx={{ mb: 2 }}>Review</Typography>
                <Stack spacing={1} sx={{ mb: 3 }}>
                  {steps.map((s, i) => (
                    <Stack key={s.key} direction="row" spacing={1} alignItems="center">
                      <Chip size="small" color={s.done ? "success" : s.applies ? "warning" : "default"}
                        label={s.done ? "Done" : s.applies ? "To do" : "Not needed"} />
                      <Button size="small" onClick={() => setActive(i)}>{s.title}</Button>
                    </Stack>
                  ))}
                </Stack>
                {data.completed ? (
                  <Stack direction="row" spacing={1}>
                    <Alert severity="success" sx={{ flex: 1 }}>Setup is complete. Fine-tune anything on the Set-up screens.</Alert>
                    <Button onClick={() => reopen()}>Go through it again</Button>
                  </Stack>
                ) : (
                  <Button variant="contained" size="large" onClick={done} disabled={finishing}>Finish setup</Button>
                )}
              </CardContent></Card>
            )}
          </>
        )}
      </Async>
    </Page>
  );
}
