/** Heads of department and deans: choose lecturers and design the timetable for their area. */
import PlanningPanel from "../components/PlanningPanel";
import { Page } from "../components/Page";

export default function PlanningPage() {
  return (
    <Page title="Teaching plan" subtitle="Who teaches each course this term, and when and where it meets.">
      <PlanningPanel />
    </Page>
  );
}
