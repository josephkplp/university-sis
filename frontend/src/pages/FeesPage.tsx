/** Student: invoices, generate a PRN for the amount to pay, and see receipts. Payments post automatically. */
import ReceiptLongIcon from "@mui/icons-material/ReceiptLong";
import { Alert, Box, Button, Card, CardContent, Chip, Divider, LinearProgress, Stack, TextField, ToggleButton, ToggleButtonGroup, Typography } from "@mui/material";
import { useState } from "react";
import { errorText, useChoosePlanMutation, useGeneratePrnMutation, useMyInvoicesQuery, usePaymentInfoQuery, useSandboxPayMutation } from "../api/api";
import type { Invoice } from "../api/types";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { config } from "../lib/config";
import { ugx, when } from "../lib/format";

/** Only shown when the deployment is a demo with the payment sandbox switched on. */
const SANDBOX = config.paymentsSandbox;

/** Group a PRN for easy reading aloud: 1234 5678 9012 3. */
const spaced = (prn: string) => prn.replace(/(\d{4})(?=\d)/g, "$1 ");

function InvoiceCard({ invoice, instructions, plans }: { invoice: Invoice; instructions?: string; plans?: { code: string; label: string }[] }) {
  const toast = useToast();
  const [amount, setAmount] = useState("");
  const [generate, { isLoading }] = useGeneratePrnMutation();
  const [sandbox, { isLoading: paying }] = useSandboxPayMutation();
  const [choose] = useChoosePlanMutation();
  const pct = Math.min(100, (Number(invoice.paid) / Number(invoice.amount || 1)) * 100);
  const owed = Number(invoice.balance) > 0;
  const prn = invoice.active_prn;

  const make = async () => {
    const res = await generate({ invoice: invoice.id, amount: amount.trim() || undefined });
    if ("error" in res) return toast.show(errorText(res.error), "error");
    setAmount("");
    toast.show("PRN generated. Pay exactly this amount before it expires.");
  };
  const pick = async (plan: string) => {
    const res = await choose({ invoice: invoice.id, plan });
    toast.show("error" in res ? errorText(res.error) : plan === "full" ? "You will pay in full." : "Payment plan set.", "error" in res ? "error" : "success");
  };
  const simulate = async () => {
    if (!prn) return;
    const res = await sandbox(prn.prn);
    toast.show("error" in res ? errorText(res.error) : "Payment received and posted automatically.", "error" in res ? "error" : "success");
  };

  return (
    <Card><CardContent>
      <Stack direction="row" justifyContent="space-between" flexWrap="wrap" spacing={1}>
        <Typography variant="h6">Invoice #{invoice.id}</Typography>
        <Typography color="text.secondary">{invoice.due_date ? `Due ${invoice.due_date}` : "No due date"}</Typography>
      </Stack>
      <LinearProgress variant="determinate" value={pct} sx={{ my: 2, height: 8, borderRadius: 4 }} />
      <Stack direction="row" justifyContent="space-between" flexWrap="wrap" spacing={2}>
        <Typography>Amount: <b>{ugx(invoice.amount)}</b></Typography>
        <Typography>Paid: <b>{ugx(invoice.paid)}</b></Typography>
        <Typography>Balance: <b>{ugx(invoice.balance)}</b></Typography>
      </Stack>

      {!!plans?.length && owed && Number(invoice.paid) === 0 && (
        <Box sx={{ mt: 2 }}>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>How do you want to pay this term?</Typography>
          <ToggleButtonGroup exclusive size="small" value={invoice.plan} onChange={(_, v) => v && pick(v)} aria-label="Payment plan">
            <ToggleButton value="full">All at once</ToggleButton>
            {plans?.map((p) => <ToggleButton key={p.code} value={p.code}>{p.label}</ToggleButton>)}
          </ToggleButtonGroup>
        </Box>
      )}
      {invoice.plan !== "full" && (
        <Stack spacing={0.5} sx={{ mt: 2 }} aria-label="Payment schedule">
          {invoice.schedule.map((p) => (
            <Stack key={p.label} direction="row" justifyContent="space-between" alignItems="center" spacing={1}>
              <Typography variant="body2">{p.label}{p.due ? ` · due ${p.due}` : ""}</Typography>
              <Stack direction="row" spacing={1} alignItems="center">
                <Typography variant="body2"><b>{ugx(p.amount)}</b></Typography>
                <Chip size="small" label={p.done ? "Paid" : "Due"} color={p.done ? "success" : "default"} />
              </Stack>
            </Stack>
          ))}
        </Stack>
      )}

      {owed && (
        <>
          <Divider sx={{ my: 2 }} />
          {prn ? (
            <Box sx={{ p: 2, borderRadius: 2, bgcolor: "background.default", border: 1, borderColor: "divider" }}>
              <Typography variant="body2" color="text.secondary">Your Payment Reference Number (PRN)</Typography>
              <Typography variant="h4" sx={{ letterSpacing: 2, my: 0.5, wordBreak: "break-all" }} aria-label="PRN">{spaced(prn.prn)}</Typography>
              <Typography>Pay exactly <b>{ugx(prn.amount)}</b> before <b>{when(prn.expires_at)}</b>.</Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>{instructions}</Typography>
              <Typography variant="body2" sx={{ mt: 1 }}>Once the bank or mobile-money agent confirms, your payment appears here by itself; there is nothing more to do.</Typography>
              {SANDBOX && (
                <Button sx={{ mt: 2 }} variant="outlined" color="secondary" onClick={simulate} disabled={paying}>
                  Demo: simulate the bank payment
                </Button>
              )}
            </Box>
          ) : (
            <Stack spacing={1.5}>
              <Typography>Generate a PRN to pay. Leave the amount empty to pay the whole balance, or enter a part payment.</Typography>
              <Stack direction={{ xs: "column", sm: "row" }} spacing={1.5}>
                <TextField label="Amount (UGX), optional" value={amount} onChange={(e) => setAmount(e.target.value)} inputMode="numeric" />
                <Button variant="contained" onClick={make} disabled={isLoading} sx={{ whiteSpace: "nowrap", minWidth: 180 }}>Generate PRN</Button>
              </Stack>
            </Stack>
          )}
          {prn && (
            <Stack direction={{ xs: "column", sm: "row" }} spacing={1.5} sx={{ mt: 2 }} alignItems={{ sm: "center" }}>
              <TextField label="Want a different amount? (UGX)" value={amount} onChange={(e) => setAmount(e.target.value)} inputMode="numeric" sx={{ maxWidth: 300 }} />
              <Button size="small" onClick={make} disabled={isLoading}>Replace with a new PRN</Button>
            </Stack>
          )}
        </>
      )}

      {invoice.payments.length > 0 && (
        <>
          <Divider sx={{ my: 2 }} />
          <Typography variant="subtitle2" sx={{ mb: 1 }}>Receipts</Typography>
          <Stack spacing={0.5}>
            {invoice.payments.map((p) => (
              <Stack key={p.id} direction="row" spacing={1} alignItems="center" flexWrap="wrap">
                <ReceiptLongIcon fontSize="small" color="secondary" />
                <Typography variant="body2"><b>{p.receipt_no}</b> · {ugx(p.amount)} · {p.method.replace("_", " ")} · {when(p.received_at)}</Typography>
              </Stack>
            ))}
          </Stack>
        </>
      )}
    </CardContent></Card>
  );
}

export default function FeesPage() {
  const { data, isLoading, error } = useMyInvoicesQuery();
  const { data: info } = usePaymentInfoQuery();
  return (
    <Page title="Fees" subtitle="Generate a PRN, pay at any partner bank or mobile-money agent, and your payment posts by itself.">
      <Async loading={isLoading} error={error}>
        {data?.length ? (
          <Stack spacing={2}>
            <Alert severity="info" icon={false}>A PRN is for one amount and expires. Always pay exactly the amount shown, and keep your receipt number.</Alert>
            {data.map((i) => <InvoiceCard key={i.id} invoice={i} instructions={info?.instructions} plans={info?.plans} />)}
          </Stack>
        ) : <Empty text="You have no invoices yet." />}
      </Async>
    </Page>
  );
}
