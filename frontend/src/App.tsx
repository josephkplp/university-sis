/**
 * The web app has three faces, chosen by asking the server what this address is
 * (`/api/site/`): a university (public home page, sign-in and the system itself),
 * the platform (public home page and the Platform Console at /console), or the
 * first-run install screen of a new on-premise installation. Screens a person has
 * no permission for are not routed.
 */
import { Box, CircularProgress, Typography } from "@mui/material";
import { Navigate, Route, Routes } from "react-router-dom";
import { useMeQuery, useSiteQuery } from "./api/api";
import type { SiteInfo } from "./api/types";
import { useAppSelector } from "./app/hooks";
import { Layout } from "./components/Layout";
import { config } from "./lib/config";
import { can, canAny } from "./lib/permissions";
import ChangePasswordPage from "./pages/ChangePasswordPage";
import ChannelsPage from "./pages/ChannelsPage";
import AdmissionsPage from "./pages/AdmissionsPage";
import ConsoleApp from "./pages/console/ConsoleApp";
import PlatformHome from "./pages/home/PlatformHome";
import UniversityHome from "./pages/home/UniversityHome";
import PeoplePage from "./pages/PeoplePage";
import DeskPage from "./pages/DeskPage";
import DocumentsPage from "./pages/DocumentsPage";
import GradingPage from "./pages/GradingPage";
import { HelpPage, TicketsPage } from "./pages/HelpPage";
import InstallPage from "./pages/InstallPage";
import LearnPage from "./pages/LearnPage";
import SetupPage, { setupPostponed } from "./pages/SetupPage";
import CoordinatorPage from "./pages/CoordinatorPage";
import ModulesPage from "./pages/ModulesPage";
import TemplatesPage from "./pages/TemplatesPage";
import PlanningPage from "./pages/PlanningPage";
import TimetablePage from "./pages/TimetablePage";
import OfferPage from "./pages/OfferPage";
import ProgressPage from "./pages/ProgressPage";
import TeachingPage from "./pages/TeachingPage";
import VerifyPage from "./pages/VerifyPage";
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
import StaffPage from "./pages/StaffPage";
import StudentsPage from "./pages/StudentsPage";

const Spinner = () => <Box sx={{ display: "grid", placeItems: "center", minHeight: "100vh" }}><CircularProgress /></Box>;

export default function App() {
  const university = useAppSelector((s) => s.auth.university);
  const site = useSiteQuery(config.tenantMode === "key" ? university : "");
  if (site.isLoading) return <Spinner />;
  const problem = site.error as { status?: number; data?: { code?: string; detail?: string } } | undefined;
  if (problem?.data?.code === "university_suspended") return <LoginPage notice={problem.data.detail} />;
  if (problem?.data?.code === "unknown_address" && config.tenantMode === "domain") return <UnknownAddress />;
  if (site.data?.scope === "install") return <InstallPage />;
  if (site.data?.scope === "platform") {
    return (
      <Routes>
        <Route index element={<PlatformHome site={site.data} />} />
        <Route path="console/*" element={<ConsoleApp />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    );
  }
  return <UniversityApp site={site.data} />;
}

/** An address that reaches the service but belongs to no university (yet). */
function UnknownAddress() {
  return (
    <Box sx={{ display: "grid", placeItems: "center", minHeight: "100vh", p: 3, textAlign: "center" }}>
      <Box sx={{ maxWidth: 480 }}>
        <Typography variant="h4" component="h1" sx={{ mb: 1 }}>No university here yet</Typography>
        <Typography color="text.secondary">
          <b>{window.location.hostname}</b> reaches University SIS, but no university uses this address.
          If you are setting it up, ask the University SIS team to add it to your university.
        </Typography>
      </Box>
    </Box>
  );
}

function UniversityApp({ site }: { site?: SiteInfo }) {
  const token = useAppSelector((s) => s.auth.access);
  const { data: profile, isLoading } = useMeQuery(undefined, { skip: !token });

  // The verification page is public: anyone holding a printed code or QR can use it.
  if (!token) {
    return (
      <Routes>
        <Route path="verify" element={<VerifyPage />} />
        <Route path="verify/:code" element={<VerifyPage />} />
        <Route index element={<UniversityHome site={site} />} />
        <Route path="student" element={<LoginPage site={site} portal="student" />} />
        <Route path="staff" element={<LoginPage site={site} portal="staff" />} />
        <Route path="*" element={<LoginPage site={site} />} />
      </Routes>
    );
  }
  if (isLoading || !profile) return <Spinner />;
  if (profile.must_change_password) return <ChangePasswordPage />;
  // A new university's administrator goes to the setup wizard first (unless they chose "later").
  const needsSetup = can(profile, "settings.manage") && profile.setup_complete === false && !setupPostponed();
  return (
    <Routes>
      <Route path="verify" element={<VerifyPage />} />
      <Route path="verify/:code" element={<VerifyPage />} />
      <Route path="login" element={<Navigate to="/" replace />} />
      <Route path="student" element={<Navigate to="/" replace />} />
      <Route path="staff" element={<Navigate to="/" replace />} />
      <Route element={<Layout profile={profile} />}>
        <Route index element={needsSetup ? <Navigate to="/setup" replace /> : <HomePage profile={profile} />} />
        {profile.is_student && (
          <>
            <Route path="courses" element={<CoursesPage />} />
            <Route path="results" element={<ResultsPage />} />
            <Route path="fees" element={<FeesPage />} />
            <Route path="learn" element={<LearnPage />} />
            <Route path="progress" element={<ProgressPage />} />
            <Route path="offer" element={<OfferPage />} />
            <Route path="timetable" element={<TimetablePage />} />
            <Route path="documents" element={<DocumentsPage />} />
            <Route path="help" element={<HelpPage />} />
            <Route path="profile" element={<ProfilePage />} />
          </>
        )}
        {can(profile, "approvals.act") && <Route path="approvals" element={<ApprovalsPage />} />}
        {can(profile, "students.view") && <Route path="students" element={<StudentsPage profile={profile} />} />}
        {can(profile, "staff.view") && <Route path="staff-records" element={<StaffPage profile={profile} site={site} />} />}
        {canAny(profile, "marks.enter", "marks.override") && <Route path="marks" element={<MarksPage profile={profile} />} />}
        {can(profile, "settings.manage") && <Route path="modules" element={<ModulesPage />} />}
        {can(profile, "teaching.plan") && <Route path="planning" element={<PlanningPage />} />}
        {can(profile, "registration.coordinate") && <Route path="coordination" element={<CoordinatorPage />} />}
        {canAny(profile, "marks.enter", "marks.override") && <Route path="teaching" element={<TeachingPage profile={profile} />} />}
        {canAny(profile, "documents.manage", "clearance.manage") && <Route path="desk" element={<DeskPage profile={profile} />} />}
        {can(profile, "tickets.handle") && <Route path="tickets" element={<TicketsPage />} />}
        {can(profile, "grading.manage") && <Route path="grading" element={<GradingPage />} />}
        {can(profile, "grading.manage") && <Route path="templates" element={<TemplatesPage />} />}
        {can(profile, "channels.manage") && <Route path="channels" element={<ChannelsPage />} />}
        {canAny(profile, "fees.view", "payments.record") && <Route path="payments" element={<PaymentsPage profile={profile} />} />}
        {can(profile, "structure.manage") && <Route path="structure" element={<StructurePage />} />}
        {can(profile, "roles.manage") && <Route path="roles" element={<RolesPage />} />}
        {can(profile, "users.manage") && <Route path="people" element={<PeoplePage site={site} />} />}
        {can(profile, "admissions.manage") && <Route path="admissions" element={<AdmissionsPage site={site} />} />}
        {can(profile, "settings.manage") && (
          <>
            <Route path="setup" element={<SetupPage />} />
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
