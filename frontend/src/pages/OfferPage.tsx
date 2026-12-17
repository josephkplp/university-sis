/** Student: the provisional admission offer, what must still be done, and a button to accept it online. */
import { Alert, Box, Button, Card, CardContent, Chip, Stack, Typography } from "@mui/material";
import CheckCircleIcon from "@mui/icons-material/CheckCircleOutline";
import RadioButtonUncheckedIcon from "@mui/icons-material/RadioButtonUnchecked";
import { errorText, useAcceptOfferMutation, useMyOfferQuery } from "../api/api";
import { Async, Empty, Page } from "../components/Page";
import { useToast } from "../components/Toast";
import { when } from "../lib/format";

export default function OfferPage() {
  const toast = useToast();
  const { data, isLoading, error } = useMyOfferQuery();
  const [accept, { isLoading: accepting }] = useAcceptOfferMutation();
  const status = data?.status;
  const act = async () => {
    const res = await accept();
    toast.show("error" in res ? errorText(res.error) : "Offer accepted.", "error" in res ? "error" : "success");
  };
  return (
    <Page title="My offer" subtitle="Your admission letter and what you must do to be fully admitted.">
      <Async loading={isLoading} error={error}>
        {!status ? <Empty text="There is no admission offer on your record." /> : (
          <Stack spacing={2}>
            <Alert severity={status.stage === "full" ? "success" : "warning"}
              action={!status.accepted_at && <Button color="inherit" disabled={accepting} onClick={act}>Accept offer</Button>}>
              {status.stage === "full" ? "You are fully admitted."
                : status.accepted_at ? `You accepted this offer on ${when(status.accepted_at)}. Complete the remaining conditions.`
                : "Provisional admission. Accept the offer and complete the conditions below to be fully admitted."}
            </Alert>
            {status.conditions.length > 0 && (
              <Card><CardContent>
                <Typography variant="h6" sx={{ mb: 1 }}>Conditions</Typography>
                {status.conditions.map((c) => (
                  <Stack key={c.text} direction="row" spacing={1} alignItems="center" sx={{ py: 0.5 }}>
                    {c.met ? <CheckCircleIcon color="success" /> : <RadioButtonUncheckedIcon color="disabled" />}
                    <Typography sx={{ flex: 1 }}>{c.text}</Typography>
                    <Chip size="small" label={c.met ? "Done" : "To do"} color={c.met ? "success" : "default"} />
                  </Stack>
                ))}
              </CardContent></Card>
            )}
            <Card><CardContent>
              <Typography variant="h6" sx={{ mb: 1 }}>Offer letter</Typography>
              <Box sx={{ whiteSpace: "pre-wrap", fontSize: 14 }}>{data?.letter}</Box>
              <Button sx={{ mt: 2 }} onClick={() => window.print()}>Print</Button>
            </CardContent></Card>
          </Stack>
        )}
      </Async>
    </Page>
  );
}
