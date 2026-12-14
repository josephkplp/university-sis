/** Finance: invoices, recording payments and issuing the semester's invoices. */
import { Box, Button, Card, Dialog, DialogActions, DialogContent, DialogTitle, MenuItem, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { errorText, useInvoicesQuery, useIssueInvoicesMutation, useRecordByPrnMutation, useRecordPaymentMutation, useSemestersQuery } from "../api/api";
import type { Invoice, Profile } from "../api/types";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { ugx } from "../lib/format";
import { can } from "../lib/permissions";
import { firstError, paymentSchema } from "../lib/schemas";

export default function PaymentsPage({ profile }: { profile: Profile }) {
  const toast = useToast();
  const { data, isLoading, error } = useInvoicesQuery();
  const { data: semesters } = useSemestersQuery();
  const [query, setQuery] = useState("");
  const [target, setTarget] = useState<Invoice | null>(null);
  const [form, setForm] = useState({ amount: "", method: "cash", reference: "" });
  const [record, { isLoading: saving }] = useRecordPaymentMutation();
  const [issue] = useIssueInvoicesMutation();
  const [byPrn, { isLoading: savingPrn }] = useRecordByPrnMutation();
  const [prnOpen, setPrnOpen] = useState(false);
  const [prnForm, setPrnForm] = useState({ prn: "", amount: "", method: "cash", reference: "" });
  const current = semesters?.find((s) => s.is_current);

  const shown = (data ?? []).filter((i) => i.student_number.toLowerCase().includes(query.toLowerCase()));

  const submit = async () => {
    if (!target) return;
    const problem = firstError(paymentSchema.safeParse(form));
    if (problem) return toast.show(problem, "error");
    const res = await record({ id: target.id, ...form });
    if ("error" in res) return toast.show(errorText(res.error), "error");
    toast.show("Payment recorded.");
    setTarget(null);
    setForm({ amount: "", method: "cash", reference: "" });
  };

  const submitPrn = async () => {
    const problem = firstError(paymentSchema.safeParse(prnForm));
    if (problem) return toast.show(problem, "error");
    const res = await byPrn({ ...prnForm, prn: prnForm.prn.replace(/\s/g, "") });
    if ("error" in res) return toast.show(errorText(res.error), "error");
    toast.show(`Payment recorded. Receipt ${res.data.receipt_no}.`);
    setPrnOpen(false);
    setPrnForm({ prn: "", amount: "", method: "cash", reference: "" });
  };

  const issueAll = async () => {
    if (!current) return;
    const res = await issue({ semester: current.id });
    if ("error" in res) toast.show(errorText(res.error), "error");
    else toast.show(`${res.data.created} invoice(s) issued.`);
  };

  return (
    <Page
      title="Fees & payments" subtitle="Record what students pay. Courses open for them once your university's clearance rule is met."
      actions={<>
        {can(profile, "payments.record") && <Button variant="contained" onClick={() => setPrnOpen(true)}>Record by PRN</Button>}
        {can(profile, "fees.manage") && current && <Button variant="outlined" onClick={issueAll}>Issue invoices for {current.year_label}</Button>}
      </>}
    >
      <TextField placeholder="Search by student number" value={query} onChange={(e) => setQuery(e.target.value)} sx={{ mb: 2, maxWidth: 360 }} />
      <Async loading={isLoading} error={error}>
        {shown.length ? (
          <Card><Box sx={{ overflowX: "auto" }}>
            <Table size="small">
              <TableHead><TableRow><TableCell>Student</TableCell><TableCell align="right">Amount</TableCell><TableCell align="right">Paid</TableCell><TableCell align="right">Balance</TableCell><TableCell /></TableRow></TableHead>
              <TableBody>
                {shown.map((i) => (
                  <TableRow key={i.id} hover>
                    <TableCell>{i.student_number}</TableCell>
                    <TableCell align="right">{ugx(i.amount)}</TableCell>
                    <TableCell align="right">{ugx(i.paid)}</TableCell>
                    <TableCell align="right"><b>{ugx(i.balance)}</b></TableCell>
                    <TableCell align="right">{can(profile, "payments.record") && Number(i.balance) > 0 && <Button size="small" onClick={() => setTarget(i)}>Record payment</Button>}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Box></Card>
        ) : <Empty text="No invoices to show." />}
      </Async>

      <Dialog open={!!target} onClose={() => setTarget(null)} fullWidth maxWidth="xs">
        <DialogTitle>Record payment</DialogTitle>
        <DialogContent>
          <Typography color="text.secondary" sx={{ mb: 2 }}>{target?.student_number} · balance {target && ugx(target.balance)}</Typography>
          <Stack spacing={2}>
            <TextField label="Amount (UGX)" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} />
            <TextField select label="Method" value={form.method} onChange={(e) => setForm({ ...form, method: e.target.value })}>
              <MenuItem value="cash">Cash</MenuItem><MenuItem value="bank">Bank</MenuItem><MenuItem value="mobile_money">Mobile money</MenuItem>
            </TextField>
            <TextField label="Receipt / transaction reference" value={form.reference} onChange={(e) => setForm({ ...form, reference: e.target.value })} helperText="Must be unique, so a payment cannot be entered twice." />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setTarget(null)}>Cancel</Button>
          <Button variant="contained" disabled={saving} onClick={submit}>Save</Button>
        </DialogActions>
      </Dialog>
      <Dialog open={prnOpen} onClose={() => setPrnOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>Record a payment by PRN</DialogTitle>
        <DialogContent>
          <Typography color="text.secondary" sx={{ mb: 2 }}>For cash or bank slips. The amount must equal the amount the student put on the PRN; the PRN is then marked paid.</Typography>
          <Stack spacing={2}>
            <TextField label="PRN" value={prnForm.prn} onChange={(e) => setPrnForm({ ...prnForm, prn: e.target.value })} inputMode="numeric" />
            <TextField label="Amount (UGX)" value={prnForm.amount} onChange={(e) => setPrnForm({ ...prnForm, amount: e.target.value })} />
            <TextField select label="Method" value={prnForm.method} onChange={(e) => setPrnForm({ ...prnForm, method: e.target.value })}>
              <MenuItem value="cash">Cash</MenuItem><MenuItem value="bank">Bank</MenuItem><MenuItem value="mobile_money">Mobile money</MenuItem>
            </TextField>
            <TextField label="Receipt / transaction reference" value={prnForm.reference} onChange={(e) => setPrnForm({ ...prnForm, reference: e.target.value })} />
          </Stack>
        </DialogContent>
        <DialogActions><Button onClick={() => setPrnOpen(false)}>Cancel</Button><Button variant="contained" disabled={savingPrn} onClick={submitPrn}>Save</Button></DialogActions>
      </Dialog>
    </Page>
  );
}
