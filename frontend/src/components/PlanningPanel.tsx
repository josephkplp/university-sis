/** Choose each course's lecturer and design the weekly timetable (coordinators, heads of department, deans). */
import { Alert, Box, Button, Card, CardContent, Chip, MenuItem, Stack, TextField, Typography } from "@mui/material";
import { useState } from "react";
import { errorText, usePlanAddSlotMutation, usePlanLecturerMutation, usePlanRemoveSlotMutation, usePlanningQuery } from "../api/api";
import type { Offering } from "../api/types";
import { Async, Empty } from "./Page";
import { useToast } from "./Toast";

export const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

function OfferingCard({ o, staff }: { o: Offering; staff: { id: number; name: string; staff_number: string }[] }) {
  const toast = useToast();
  const [setLecturer] = usePlanLecturerMutation();
  const [addSlot] = usePlanAddSlotMutation();
  const [removeSlot] = usePlanRemoveSlotMutation();
  const [slot, setSlot] = useState({ weekday: 0, start_time: "09:00", end_time: "11:00", venue: "" });
  const say = (res: { error?: unknown }, ok: string) => toast.show(res.error ? errorText(res.error as never) : ok, res.error ? "error" : "success");

  return (
    <Card><CardContent>
      <Stack direction={{ xs: "column", md: "row" }} justifyContent="space-between" spacing={2}>
        <Box sx={{ minWidth: 0 }}>
          <Typography fontWeight={600}>{o.course_code} · {o.course_title}</Typography>
          <Typography variant="body2" color="text.secondary">{o.registered} registered</Typography>
        </Box>
        <TextField select size="small" label="Lecturer" sx={{ minWidth: 260 }} value={o.lecturer ?? ""}
          onChange={async (e) => say(await setLecturer({ offering: o.id, staff: e.target.value === "" ? null : Number(e.target.value) }), "Lecturer chosen. They have been told and students can see the name.")}>
          <MenuItem value="">Not chosen yet</MenuItem>
          {staff.map((m) => <MenuItem key={m.id} value={m.id}>{m.name} ({m.staff_number})</MenuItem>)}
        </TextField>
      </Stack>
      <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap" sx={{ mt: 1.5 }}>
        {(o.slots ?? []).length === 0 && <Typography variant="body2" color="text.secondary">No timetable yet.</Typography>}
        {(o.slots ?? []).map((s) => (
          <Chip key={s.id} label={`${DAYS[s.weekday].slice(0, 3)} ${s.start_time.slice(0, 5)}-${s.end_time.slice(0, 5)} · ${s.venue}`}
            onDelete={async () => say(await removeSlot(s.id), "Slot removed.")} />
        ))}
      </Stack>
      <Stack direction={{ xs: "column", md: "row" }} spacing={1} sx={{ mt: 1.5 }}>
        <TextField select size="small" label="Day" value={slot.weekday} onChange={(e) => setSlot({ ...slot, weekday: Number(e.target.value) })} sx={{ minWidth: 130 }}>
          {DAYS.map((d, i) => <MenuItem key={d} value={i}>{d}</MenuItem>)}
        </TextField>
        <TextField size="small" type="time" label="From" value={slot.start_time} onChange={(e) => setSlot({ ...slot, start_time: e.target.value })} InputLabelProps={{ shrink: true }} />
        <TextField size="small" type="time" label="To" value={slot.end_time} onChange={(e) => setSlot({ ...slot, end_time: e.target.value })} InputLabelProps={{ shrink: true }} />
        <TextField size="small" label="Venue" value={slot.venue} onChange={(e) => setSlot({ ...slot, venue: e.target.value })} sx={{ flex: 1, minWidth: 160 }} />
        <Button variant="outlined" sx={{ whiteSpace: "nowrap", flexShrink: 0 }} disabled={!slot.venue.trim()} onClick={async () => say(await addSlot({ offering: o.id, ...slot }), "Slot added. Registered students see it on their timetable.")}>Add slot</Button>
      </Stack>
    </CardContent></Card>
  );
}

export default function PlanningPanel() {
  const { data, isLoading, error } = usePlanningQuery();
  return (
    <Async loading={isLoading} error={error}>
      <Alert severity="info" sx={{ mb: 2 }}>
        Choose the lecturer of each course and set its weekly times and venues. Clashes of venue or lecturer are refused. Students see the lecturer's name and their own timetable at once.
      </Alert>
      {data && data.offerings.length === 0 ? <Empty text="No courses are on offer in your area this term." /> : (
        <Stack spacing={1.5}>{data?.offerings.map((o) => <OfferingCard key={o.id} o={o} staff={data.staff} />)}</Stack>
      )}
    </Async>
  );
}
