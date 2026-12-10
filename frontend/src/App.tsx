import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AppShell } from "@/components/AppShell";
import { AdminRoute, ProtectedRoute } from "@/components/ProtectedRoute";
import { AuthProvider } from "@/context/AuthContext";
import Admin from "@/pages/Admin";
import Compare from "@/pages/Compare";
import Dashboard from "@/pages/Dashboard";
import FindMySize from "@/pages/FindMySize";
import FitCheck from "@/pages/FitCheck";
import FitGuide from "@/pages/FitGuide";
import Landing from "@/pages/Landing";
import Login from "@/pages/Login";
import Measurements from "@/pages/Measurements";
import NotFound from "@/pages/NotFound";
import Profile from "@/pages/Profile";
import Register from "@/pages/Register";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/how-it-works" element={<Landing section="how" />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/fit-guide" element={<FitGuide publicView />} />
          <Route path="/fit-check" element={<FitCheck />} />

          <Route element={<ProtectedRoute />}>
            <Route path="/app" element={<AppShell />}>
              <Route index element={<Dashboard />} />
              <Route path="find-my-size" element={<FindMySize />} />
              <Route path="compare" element={<Compare />} />
              <Route path="measurements" element={<Measurements />} />
              <Route path="fit-guide" element={<FitGuide />} />
              <Route path="profile" element={<Profile />} />
            </Route>
          </Route>

          <Route element={<AdminRoute />}>
            <Route path="/app/admin" element={<AppShell />}>
              <Route index element={<Admin />} />
            </Route>
          </Route>

          <Route path="/dashboard" element={<Navigate to="/app" replace />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
