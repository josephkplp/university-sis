/** Student: the weekly timetable of the courses they are registered for, with lecturer and venue. */
import { Box, Card, CardContent, Stack, Typography } from "@mui/material";
import { useMyTimetableQuery } from "../api/api";
import { DAYS } from "../components/PlanningPanel";
import { Async, Empty, Page } from "../components/Page";

export default function TimetablePage() {
  const { data, isLoading, error } = useMyTimetableQuery();
  const days = DAYS.map((d, i) => ({ d, rows: (data ?? []).filter((r) => r.weekday === i) })).filter((x) => x.rows.length);
  return (
    <Page title="My timetable" subtitle="When and where your registered courses meet, and who teaches them.">
      <Async loading={isLoading} error={error}>
        {days.length === 0 ? <Empty text="Nothing on your timetable yet. Register for courses, or wait for the timetable to be published." /> : (
          <Stack spacing={2}>
            {days.map(({ d, rows }) => (
              <Box key={d}>
                <Typography variant="h6" sx={{ mb: 1 }}>{d}</Typography>
                <Stack spacing={1}>
                  {rows.map((r) => (
                    <Card key={`${r.course_code}${r.start_time}`}><CardContent>
                      <Typography fontWeight={600}>{r.start_time}-{r.end_time} · {r.course_code} {r.course_title}</Typography>
                      <Typography variant="body2" color="text.secondary">{r.venue}{r.lecturer_name ? ` · ${r.lecturer_name}` : ""}</Typography>
                    </CardContent></Card>
                  ))}
                </Stack>
              </Box>
            ))}
          </Stack>
        )}
      </Async>
    </Page>
  );
}
