/**
 * Application shell. Phones get a top bar, a slide-in menu and a bottom
 * navigation for the main screens; desktops get a permanent side menu.
 */
import AccountTreeIcon from "@mui/icons-material/AccountTree";
import AdminPanelSettingsIcon from "@mui/icons-material/AdminPanelSettings";
import AutoModeIcon from "@mui/icons-material/AutoMode";
import AssignmentIcon from "@mui/icons-material/Assignment";
import FactCheckIcon from "@mui/icons-material/FactCheck";
import GradeIcon from "@mui/icons-material/Grade";
import BadgeIcon from "@mui/icons-material/Badge";
import GroupsIcon from "@mui/icons-material/Groups";
import HowToRegIcon from "@mui/icons-material/HowToReg";
import PersonAddIcon from "@mui/icons-material/PersonAdd";
import HomeIcon from "@mui/icons-material/Home";
import LogoutIcon from "@mui/icons-material/Logout";
import MenuIcon from "@mui/icons-material/Menu";
import NotificationsIcon from "@mui/icons-material/Notifications";
import PaymentsIcon from "@mui/icons-material/Payments";
import PersonIcon from "@mui/icons-material/Person";
import RocketLaunchIcon from "@mui/icons-material/RocketLaunch";
import RouteIcon from "@mui/icons-material/Route";
import AccountBalanceIcon from "@mui/icons-material/AccountBalance";
import DescriptionIcon from "@mui/icons-material/Description";
import MenuBookIcon from "@mui/icons-material/MenuBook";
import SupportAgentIcon from "@mui/icons-material/SupportAgent";
import SchoolIcon from "@mui/icons-material/School";
import TuneIcon from "@mui/icons-material/Tune";
import {
  AppBar, Badge, BottomNavigation, BottomNavigationAction, Box, Divider, Drawer, IconButton, List,
  ListItemButton, ListItemIcon, ListItemText, ListSubheader, Paper, Toolbar, Typography, useMediaQuery,
} from "@mui/material";
import { useTheme } from "@mui/material/styles";
import { useState, type ReactNode } from "react";
import { Link as RouterLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useInboxQuery, useNoticesQuery } from "../api/api";
import type { Profile } from "../api/types";
import { useAppDispatch } from "../app/hooks";
import { signedOut } from "../app/authSlice";
import { can, canAny, hasModule, pageOn } from "../lib/permissions";
import ExtensionIcon from "@mui/icons-material/Extension";

interface NavItem { to: string; label: string; icon: ReactNode; group: string }

/** Menu entries the person is allowed to see. */
export function navFor(profile: Profile): NavItem[] {
  const items: NavItem[] = [{ to: "/", label: "Home", icon: <HomeIcon />, group: "Main" }];
  if (profile.is_student) {
    items.push(
      { to: "/courses", label: "Courses", icon: <SchoolIcon />, group: "Student" },
      { to: "/results", label: "Results", icon: <GradeIcon />, group: "Student" },
      { to: "/fees", label: "Fees", icon: <PaymentsIcon />, group: "Student" },
      { to: "/timetable", label: "Timetable", icon: <SchoolIcon />, group: "Student" },
      { to: "/progress", label: "My progress", icon: <SchoolIcon />, group: "Student" },
      { to: "/learn", label: "My learning", icon: <MenuBookIcon />, group: "Student" },
      { to: "/documents", label: "Documents", icon: <DescriptionIcon />, group: "Student" },
      { to: "/help", label: "Help desk", icon: <SupportAgentIcon />, group: "Student" },
      { to: "/profile", label: "My profile", icon: <PersonIcon />, group: "Student" },
    );
  }
  if (can(profile, "approvals.act")) items.push({ to: "/approvals", label: "Approvals", icon: <FactCheckIcon />, group: "Work" });
  if (can(profile, "admissions.manage")) items.push({ to: "/admissions", label: "Admissions", icon: <HowToRegIcon />, group: "Work" });
  if (can(profile, "students.view")) items.push({ to: "/students", label: "Students", icon: <GroupsIcon />, group: "Work" });
  if (can(profile, "staff.view")) items.push({ to: "/staff-records", label: "Staff", icon: <BadgeIcon />, group: "Work" });
  if (canAny(profile, "marks.enter", "marks.override")) items.push({ to: "/marks", label: "Marks", icon: <AssignmentIcon />, group: "Work" });
  if (can(profile, "teaching.plan") && !can(profile, "registration.coordinate")) items.push({ to: "/planning", label: "Teaching plan", icon: <FactCheckIcon />, group: "Work" });
  if (can(profile, "registration.coordinate")) items.push({ to: "/coordination", label: "Coordination", icon: <FactCheckIcon />, group: "Work" });
  if (canAny(profile, "marks.enter", "marks.override")) items.push({ to: "/teaching", label: "Teaching", icon: <MenuBookIcon />, group: "Work" });
  if (canAny(profile, "documents.manage", "clearance.manage")) items.push({ to: "/desk", label: "Document desk", icon: <DescriptionIcon />, group: "Work" });
  if (can(profile, "tickets.handle")) items.push({ to: "/tickets", label: "Student tickets", icon: <SupportAgentIcon />, group: "Work" });
  if (canAny(profile, "fees.view", "payments.record")) items.push({ to: "/payments", label: "Fees & payments", icon: <PaymentsIcon />, group: "Work" });
  if (can(profile, "grading.manage")) items.push({ to: "/grading", label: "Grading", icon: <GradeIcon />, group: "Set-up" });
  if (can(profile, "grading.manage")) items.push({ to: "/templates", label: "Document templates", icon: <DescriptionIcon />, group: "Set-up" });
  if (can(profile, "channels.manage")) items.push({ to: "/channels", label: "Payment channels", icon: <AccountBalanceIcon />, group: "Set-up" });
  if (can(profile, "structure.manage")) items.push({ to: "/structure", label: "Structure", icon: <AccountTreeIcon />, group: "Set-up" });
  if (can(profile, "users.manage")) items.push({ to: "/people", label: "People", icon: <PersonAddIcon />, group: "Set-up" });
  if (can(profile, "roles.manage")) items.push({ to: "/roles", label: "Roles", icon: <AdminPanelSettingsIcon />, group: "Set-up" });
  if (can(profile, "settings.manage")) {
    items.push(
      { to: "/setup", label: profile.setup_complete === false ? "Setup wizard (to finish)" : "Setup wizard", icon: <RocketLaunchIcon />, group: "Set-up" },
      { to: "/settings", label: "University rules", icon: <TuneIcon />, group: "Set-up" },
      { to: "/flows", label: "Approval chains", icon: <RouteIcon />, group: "Set-up" },
      { to: "/automation", label: "Automation", icon: <AutoModeIcon />, group: "Set-up" },
    );
  }
  const modulesPage = can(profile, "settings.manage") ? [{ to: "/modules", label: "Modules", icon: <ExtensionIcon />, group: "Set-up" }] : [];
  return [...items, ...modulesPage].filter((i) => pageOn(profile, i.to) || (i.to === "/channels" && (hasModule(profile, "fees") || hasModule(profile, "admissions"))));
}

const DRAWER = 264;

export function Layout({ profile }: { profile: Profile }) {
  const theme = useTheme();
  const desktop = useMediaQuery(theme.breakpoints.up("md"));
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const dispatch = useAppDispatch();
  const items = navFor(profile);
  const { data: inbox } = useInboxQuery(undefined, { skip: !can(profile, "approvals.act"), pollingInterval: 60000 });
  const { data: notices } = useNoticesQuery(undefined, { pollingInterval: 60000 });
  const unread = notices?.filter((n) => !n.read).length ?? 0;
  const bottom = items.slice(0, 4);
  const groups = [...new Set(items.map((i) => i.group))];

  const menu = (
    <Box sx={{ height: "100%", bgcolor: "primary.main", color: "#fff" }}>
      <Toolbar sx={{ gap: 1.5 }}>
        <SchoolIcon sx={{ color: "#c9a24b" }} />
        <Box>
          <Typography variant="h6" sx={{ lineHeight: 1.1, fontSize: "1.05rem" }}>{profile.university}</Typography>
          <Typography variant="caption" sx={{ opacity: 0.75 }}>Student Information System</Typography>
        </Box>
      </Toolbar>
      <Divider sx={{ borderColor: "rgba(255,255,255,0.15)" }} />
      <List dense>
        {groups.map((group) => (
          <Box key={group}>
            {group !== "Main" && (
              <ListSubheader sx={{ bgcolor: "transparent", color: "#c9a24b", lineHeight: "32px", mt: 1 }}>{group}</ListSubheader>
            )}
            {items.filter((i) => i.group === group).map((item) => (
              <ListItemButton
                key={item.to}
                component={RouterLink}
                to={item.to}
                selected={pathname === item.to}
                onClick={() => setOpen(false)}
                sx={{ mx: 1, borderRadius: 2, "&.Mui-selected": { bgcolor: "rgba(201,162,75,0.2)" } }}
              >
                <ListItemIcon sx={{ color: "inherit", minWidth: 38 }}>{item.icon}</ListItemIcon>
                <ListItemText primary={item.label} />
              </ListItemButton>
            ))}
          </Box>
        ))}
      </List>
    </Box>
  );

  return (
    <Box sx={{ display: "flex", minHeight: "100vh" }}>
      <AppBar position="fixed" color="inherit" elevation={0} sx={{ borderBottom: 1, borderColor: "divider", ml: { md: `${DRAWER}px` }, width: { md: `calc(100% - ${DRAWER}px)` } }}>
        <Toolbar>
          {!desktop && <IconButton edge="start" onClick={() => setOpen(true)} aria-label="Open menu"><MenuIcon /></IconButton>}
          <Typography variant="h6" sx={{ flexGrow: 1, ml: desktop ? 0 : 1, fontSize: "1.05rem" }}>
            {profile.full_name}
          </Typography>
          <IconButton aria-label="Notifications" onClick={() => navigate("/")}>
            <Badge badgeContent={(inbox?.length ?? 0) + unread} color="secondary"><NotificationsIcon /></Badge>
          </IconButton>
          <IconButton aria-label="Sign out" onClick={() => dispatch(signedOut())}><LogoutIcon /></IconButton>
        </Toolbar>
      </AppBar>

      {desktop ? (
        <Drawer variant="permanent" sx={{ width: DRAWER, "& .MuiDrawer-paper": { width: DRAWER, border: 0 } }} open>{menu}</Drawer>
      ) : (
        <Drawer open={open} onClose={() => setOpen(false)} sx={{ "& .MuiDrawer-paper": { width: DRAWER } }}>{menu}</Drawer>
      )}

      <Box component="main" sx={{ flexGrow: 1, minWidth: 0, px: { xs: 2, md: 4 }, pt: 11, pb: { xs: 12, md: 6 } }}>
        <Box sx={{ maxWidth: 1080, mx: "auto" }}>
          <Outlet />
          <Typography variant="caption" color="text.secondary" component="p" sx={{ mt: 6, textAlign: "center" }}>
            Final-year project · Kalibbala Joseph · Nexus International University
          </Typography>
        </Box>
      </Box>

      {!desktop && (
        <Paper elevation={3} sx={{ position: "fixed", bottom: 0, left: 0, right: 0, zIndex: 1100, pb: "env(safe-area-inset-bottom)" }}>
          <BottomNavigation showLabels value={bottom.some((i) => i.to === pathname) ? pathname : false} onChange={(_, to) => navigate(to)}>
            {bottom.map((i) => <BottomNavigationAction key={i.to} value={i.to} label={i.label} icon={i.icon} />)}
          </BottomNavigation>
        </Paper>
      )}
    </Box>
  );
}
