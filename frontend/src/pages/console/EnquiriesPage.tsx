/**
 * Requests for a demonstration or a quote, sent from the product's home page. The team follows
 * them up and, once a university signs up, onboards it straight from the enquiry.
 */
import { Box, Button, Card, CardContent, Chip, MenuItem, Stack, TextField, Typography } from "@mui/material";
import { Link as RouterLink } from "react-router-dom";
import { errorText, useEnquiriesQuery, useUpdateEnquiryMutation } from "../../api/api";
import type { Enquiry } from "../../api/types";
import { Async, Empty, Page } from "../../components/Page";
import { useToast } from "../../components/Toast";

const STATUS: Record<Enquiry["status"], [string, "default" | "info" | "success" | "warning"]> = {
  new: ["New", "warning"], contacted: ["Contacted", "info"], won: ["Signed up", "success"], closed: ["Closed", "default"],
};
export const PLAN_NAMES = { starter: "Starter", standard: "Standard", enterprise: "Enterprise" } as const;

export default function EnquiriesPage() {
  const toast = useToast();
  const enquiries = useEnquiriesQuery();
  const [update] = useUpdateEnquiryMutation();

  return (
    <Page title="Enquiries" subtitle="Requests for a demonstration or a quote from the University SIS home page.">
      <Async loading={enquiries.isLoading} error={enquiries.error}>
        {enquiries.data?.length ? (
          <Stack spacing={2}>
            {enquiries.data.map((e) => (
              <Card key={e.id}><CardContent>
                <Stack direction={{ xs: "column", md: "row" }} spacing={2} justifyContent="space-between">
                  <Box sx={{ flex: 1 }}>
                    <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 0.5, flexWrap: "wrap", gap: 1 }}>
                      <Typography variant="h6">{e.institution}</Typography>
                      <Chip size="small" label={STATUS[e.status][0]} color={STATUS[e.status][1]} />
                      <Chip size="small" variant="outlined" label={`${PLAN_NAMES[e.plan]} · ${e.deployment === "onprem" ? "on-premise" : "hosted"}`} />
                      {e.students && <Chip size="small" variant="outlined" label={`${e.students.toLocaleString()} students`} />}
                    </Stack>
                    <Typography variant="body2">
                      {e.name} · <a href={`mailto:${e.email}`}>{e.email}</a>{e.phone && ` · ${e.phone}`}{e.website && ` · ${e.website}`}
                    </Typography>
                    {e.message && <Typography variant="body2" color="text.secondary" sx={{ mt: 1, whiteSpace: "pre-wrap" }}>{e.message}</Typography>}
                    <Typography variant="caption" color="text.secondary">Received {new Date(e.created_at).toLocaleString()}</Typography>
                  </Box>
                  <Stack spacing={1} sx={{ minWidth: 200 }}>
                    <TextField select size="small" label="Status" value={e.status} onChange={async (ev) => {
                      const res = await update({ id: e.id, status: ev.target.value as Enquiry["status"] });
                      if ("error" in res) toast.show(errorText(res.error), "error");
                    }}>
                      {Object.entries(STATUS).map(([value, [label]]) => <MenuItem key={value} value={value}>{label}</MenuItem>)}
                    </TextField>
                    {e.university
                      ? <Button variant="outlined" component={RouterLink} to={`/console/universities/${e.university}`}>Open university</Button>
                      : <Button variant="contained" component={RouterLink} to={`/console/onboard?enquiry=${e.id}`}>Onboard</Button>}
                  </Stack>
                </Stack>
              </CardContent></Card>
            ))}
          </Stack>
        ) : <Empty text="No enquiries yet. They arrive from the form on the home page." />}
      </Async>
    </Page>
  );
}
