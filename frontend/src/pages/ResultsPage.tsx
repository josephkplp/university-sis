/** Student: official transcript built from approved results. */
import { Card, CardContent, Chip, Stack, Table, TableBody, TableCell, TableHead, TableRow, Typography, Box } from "@mui/material";
import { useTranscriptQuery } from "../api/api";
import { Async, Empty, Page } from "../components/Page";

export default function ResultsPage() {
  const { data, isLoading, error } = useTranscriptQuery();
  return (
    <Page title="Results" subtitle="Only results approved by your university appear here.">
      <Async loading={isLoading} error={error}>
        {data && (
          <>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2} sx={{ mb: 3 }}>
              <Card sx={{ flex: 1 }}><CardContent>
                <Typography variant="body2" color="text.secondary">Cumulative GPA</Typography>
                <Typography variant="h3">{data.cgpa}</Typography>
              </CardContent></Card>
              <Card sx={{ flex: 1 }}><CardContent>
                <Typography variant="body2" color="text.secondary">Credits earned</Typography>
                <Typography variant="h3">{data.credits_earned}</Typography>
              </CardContent></Card>
            </Stack>
            {data.semesters.length === 0 && <Empty text="No approved results yet." />}
            {data.semesters.map((s) => (
              <Card key={s.semester} sx={{ mb: 2 }}>
                <CardContent>
                  <Stack direction="row" justifyContent="space-between" sx={{ mb: 1 }}>
                    <Typography variant="h6">{s.semester}</Typography>
                    <Chip label={`GPA ${s.gpa}`} color="primary" variant="outlined" />
                  </Stack>
                  <Box sx={{ overflowX: "auto" }}>
                    <Table size="small">
                      <TableHead><TableRow><TableCell>Course</TableCell><TableCell align="right">Credits</TableCell><TableCell align="right">Mark</TableCell><TableCell align="right">Grade</TableCell></TableRow></TableHead>
                      <TableBody>
                        {s.courses.map((c) => (
                          <TableRow key={c.course_code}>
                            <TableCell>{c.course_code} · {c.course_title}</TableCell>
                            <TableCell align="right">{c.credits}</TableCell>
                            <TableCell align="right">{c.total}</TableCell>
                            <TableCell align="right"><b>{c.letter}</b></TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </Box>
                </CardContent>
              </Card>
            ))}
          </>
        )}
      </Async>
    </Page>
  );
}
