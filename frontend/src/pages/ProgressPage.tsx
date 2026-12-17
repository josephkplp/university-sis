/** Student: progress through the programme's modules, independent of the intake date. */
import { Alert, Box, Card, CardContent, Chip, LinearProgress, Stack, Typography } from "@mui/material";
import { useMyProgressQuery } from "../api/api";
import type { ModuleRow } from "../api/types";
import { Async, Empty, Page } from "../components/Page";

const STATE: Record<ModuleRow["state"], { label: string; color: "success" | "error" | "info" | "warning" | "default" }> = {
  passed: { label: "Passed", color: "success" },
  failed: { label: "Failed: retake", color: "error" },
  in_progress: { label: "This term", color: "info" },
  offered: { label: "Offered to you", color: "warning" },
  remaining: { label: "To do", color: "default" },
};

export default function ProgressPage() {
  const { data, isLoading, error } = useMyProgressQuery();
  const stages = [...new Set((data?.modules ?? []).map((m) => m.stage))].sort((a, b) => a - b);
  return (
    <Page title="My progress" subtitle="Your programme is a map of modules. You move along it by passing modules, whenever you joined.">
      <Async loading={isLoading} error={error}>
        {data && data.modules.length === 0 && <Empty text="Your coordinator has not set up the modules of your programme yet." />}
        {data && data.modules.length > 0 && (
          <>
            <Card sx={{ mb: 3 }}><CardContent>
              <Typography variant="h5">{data.summary.modules_passed} of {data.summary.modules_total} modules passed</Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>{data.summary.credits_passed} of {data.summary.credits_total} credits · {data.summary.core_remaining} core modules left{data.summary.failed ? ` · ${data.summary.failed} to retake` : ""}</Typography>
              <LinearProgress variant="determinate" value={data.summary.percent} sx={{ height: 10, borderRadius: 5 }} />
            </CardContent></Card>

            <Typography variant="h6" sx={{ mb: 1 }}>Suggested for this term</Typography>
            {data.proposal.length ? (
              <Stack spacing={1} sx={{ mb: 3 }}>
                {data.proposal.map((m) => (
                  <Alert key={m.code} severity={m.state === "failed" ? "warning" : "success"}>{m.code} · {m.title} ({m.credits} credits){m.state === "failed" ? " is a retake" : ""}</Alert>
                ))}
                <Typography variant="caption" color="text.secondary">Your coordinator offers these to you; accept them under Courses.</Typography>
              </Stack>
            ) : <Box sx={{ mb: 3 }}><Empty text="Nothing is available to take this term. See the reasons below." /></Box>}

            {stages.map((stage) => (
              <Box key={stage} sx={{ mb: 2 }}>
                <Typography variant="subtitle2" color="text.secondary" sx={{ mb: 0.5 }}>Stage {stage}</Typography>
                <Stack spacing={1}>
                  {data.modules.filter((m) => m.stage === stage).map((m) => (
                    <Card key={m.curriculum} variant="outlined"><CardContent sx={{ py: 1.5, display: "flex", gap: 1.5, alignItems: "center", flexWrap: "wrap" }}>
                      <Stack sx={{ flex: 1, minWidth: 180 }}>
                        <Typography fontWeight={600}>{m.code} · {m.title}</Typography>
                        <Typography variant="caption" color="text.secondary">{m.credits} credits · {m.is_core ? "core" : "elective"}{m.reason ? ` · ${m.reason}` : ""}</Typography>
                      </Stack>
                      {m.proposed && <Chip size="small" color="success" variant="outlined" label="Next" />}
                      <Chip size="small" color={STATE[m.state].color} label={STATE[m.state].label} />
                    </CardContent></Card>
                  ))}
                </Stack>
              </Box>
            ))}
          </>
        )}
      </Async>
    </Page>
  );
}
