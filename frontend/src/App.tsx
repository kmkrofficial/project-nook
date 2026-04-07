import { BrowserRouter as Router, Routes, Route, Navigate } from "react-router-dom";
import DashboardLayout from "@/layouts/dashboard-layout";
import DashboardPage from "@/pages/dashboard/page";
import CalendarPage from "@/pages/calendar/page";
import TasksPage from "@/pages/tasks/page";
import JournalPage from "@/pages/journal/page";
import ContactsPage from "@/pages/contacts/page";
import SettingsPage from "@/pages/settings/page";
import LoginPage from "@/pages/login/page";
import AdminPage from "@/pages/admin/page";
import AuthGuard from "@/components/auth-guard";

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/login" element={<LoginPage />} />

        <Route element={<AuthGuard />}>
          <Route path="/" element={<DashboardLayout />}>
            <Route index element={<DashboardPage />} />
            <Route path="calendar" element={<CalendarPage />} />
            <Route path="tasks" element={<TasksPage />} />
            <Route path="journal" element={<JournalPage />} />
            <Route path="contacts" element={<ContactsPage />} />
            <Route path="settings" element={<SettingsPage />} />
            <Route path="admin" element={<AdminPage />} />
          </Route>
        </Route>

        {/* Fallback route */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Router>
  );
}

export default App;
