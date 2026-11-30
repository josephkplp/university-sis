/** Student: invoices with amounts paid and outstanding. */
import { Card, CardContent, LinearProgress, Stack, Typography } from "@mui/material";
import { useMyInvoicesQuery } from "../api/api";
import { Async, Empty, Page } from "../components/Page";
import { ugx } from "../lib/format";

export default function FeesPage() {
  const { data, isLoading, error } = useMyInvoicesQuery();
  return (
    <Page title="Fees" subtitle="Payments are recorded by the finance office and appear here.">
      <Async loading={isLoading} error={error}>
        {data?.length ? (
          <Stack spacing={2}>
            {data.map((i) => {
              const pct = Math.min(100, (Number(i.paid) / Number(i.amount || 1)) * 100);
              return (
                <Card key={i.id}><CardContent>
                  <Stack direction="row" justifyContent="space-between" flexWrap="wrap" spacing={1}>
                    <Typography variant="h6">Invoice #{i.id}</Typography>
                    <Typography color="text.secondary">{i.due_date ? `Due ${i.due_date}` : "No due date"}</Typography>
                  </Stack>
                  <LinearProgress variant="determinate" value={pct} sx={{ my: 2, height: 8, borderRadius: 4 }} />
                  <Stack direction="row" justifyContent="space-between" flexWrap="wrap" spacing={2}>
                    <Typography>Amount: <b>{ugx(i.amount)}</b></Typography>
                    <Typography>Paid: <b>{ugx(i.paid)}</b></Typography>
                    <Typography>Balance: <b>{ugx(i.balance)}</b></Typography>
                  </Stack>
                </CardContent></Card>
              );
            })}
          </Stack>
        ) : <Empty text="You have no invoices yet." />}
      </Async>
    </Page>
  );
}
