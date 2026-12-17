/** Student: official transcript built from approved results, following the university's term and CGPA rules. */
import { Button, Card, CardContent, Chip, Stack, Typography } from "@mui/material";
import { Link as RouterLink } from "react-router-dom";
import { useTranscriptQuery } from "../api/api";
import { TranscriptTable } from "../components/GridTable";
import { Async, Empty, Page } from "../components/Page";

const POLICY: Record<string, string> = {
  latest: "For a repeated course, the latest attempt counts towards your CGPA.",
  best: "For a repeated course, your best attempt counts towards your CGPA.",
  all: "Every attempt of a repeated course counts towards your CGPA.",
};

export default function ResultsPage() {
  const { data, isLoading, error } = useTranscriptQuery();
  return (
    <Page title="Results" subtitle="Only results approved by your university appear here.">
      <Async loading={isLoading} error={error}>
        {data && (
          <>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2} sx={{ mb: 2 }}>
              <Card sx={{ flex: 1 }}><CardContent>
                <Typography variant="body2" color="text.secondary">Cumulative GPA</Typography>
                <Typography variant="h3">{data.cgpa}</Typography>
                {data.classification && <Chip sx={{ mt: 1 }} color="secondary" variant="outlined" label={data.classification} />}
              </CardContent></Card>
              <Card sx={{ flex: 1 }}><CardContent>
                <Typography variant="body2" color="text.secondary">Credits earned</Typography>
                <Typography variant="h3">{data.credits_earned}</Typography>
              </CardContent></Card>
            </Stack>
            {data.terms.length > 0 && (
              <Button component={RouterLink} to="/documents" variant="outlined" sx={{ mb: 2 }}>Get a verifiable statement for employers</Button>
            )}
            <Typography variant="caption" color="text.secondary" component="p" sx={{ mb: 3 }}>
              Your university has {data.term_system === "trimester" ? "three trimesters" : "two semesters"} a year. {POLICY[data.retake_policy]}
            </Typography>
            {data.years.length > 1 && (
              <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap" sx={{ mb: 2 }}>
                {data.years.map((y) => <Chip key={y.year_label} variant="outlined" label={`${y.year_label} GPA ${y.gpa}`} />)}
              </Stack>
            )}
            {data.terms.length === 0 && <Empty text="No approved results yet." />}
            {data.terms.map((t) => (
              <Card key={t.term} sx={{ mb: 2 }}>
                <CardContent>
                  <Stack direction="row" justifyContent="space-between" sx={{ mb: 1 }}>
                    <Typography variant="h6">{t.term}</Typography>
                    <Chip label={`GPA ${t.gpa}`} color="primary" variant="outlined" />
                  </Stack>
                  <TranscriptTable courses={t.courses} gpa={t.gpa} />
                </CardContent>
              </Card>
            ))}
          </>
        )}
      </Async>
    </Page>
  );
}
