/** Routes. Screens a person has no permission for are not routed at all. */
import { Box, CircularProgress } from "@mui/material";
import { Navigate, Route, Routes } from "react-router-dom";
import { useMeQuery } from "./api/api";
import { useAppSelector } from "./app/hooks";
import { Layout } from "./components/Layout";
import { can, canAny } from "./lib/permissions";
import AutomationPage from "./pages/AutomationPage";
import ApprovalsPage from "./pages/ApprovalsPage";
import CoursesPage from "./pages/CoursesPage";
import FeesPage from "./pages/FeesPage";
import FlowsPage from "./pages/FlowsPage";
import HomePage from "./pages/HomePage";
import LoginPage from "./pages/LoginPage";
import MarksPage from "./pages/MarksPage";
import PaymentsPage from "./pages/PaymentsPage";
import ProfilePage from "./pages/ProfilePage";
import ResultsPage from "./pages/ResultsPage";
import RolesPage from "./pages/RolesPage";
import SettingsPage from "./pages/SettingsPage";
import StructurePage from "./pages/StructurePage";
import StudentsPage from "./pages/StudentsPage";

export default function App() {
  const token = useAppSelector((s) => s.auth.access);
  const { data: profile, isLoading } = useMeQuery(undefined, { skip: !token });

  if (!token) return <LoginPage />;
  if (isLoading || !profile) {
    return <Box sx={{ display: "grid", placeItems: "center", minHeight: "100vh" }}><CircularProgress /></Box>;
  }
  return (
    <Routes>
      <Route element={<Layout profile={profile} />}>
        <Route index element={<HomePage profile={profile} />} />
        {profile.is_student && (
          <>
            <Route path="courses" element={<CoursesPage />} />
            <Route path="results" element={<ResultsPage />} />
            <Route path="fees" element={<FeesPage />} />
            <Route path="profile" element={<ProfilePage />} />
          </>
        )}
        {can(profile, "approvals.act") && <Route path="approvals" element={<ApprovalsPage />} />}
        {can(profile, "students.view") && <Route path="students" element={<StudentsPage profile={profile} />} />}
        {canAny(profile, "marks.enter", "marks.override") && <Route path="marks" element={<MarksPage />} />}
        {canAny(profile, "fees.view", "payments.record") && <Route path="payments" element={<PaymentsPage profile={profile} />} />}
        {can(profile, "structure.manage") && <Route path="structure" element={<StructurePage />} />}
        {can(profile, "roles.manage") && <Route path="roles" element={<RolesPage />} />}
        {can(profile, "settings.manage") && (
          <>
            <Route path="settings" element={<SettingsPage />} />
            <Route path="flows" element={<FlowsPage />} />
            <Route path="automation" element={<AutomationPage />} />
          </>
        )}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
