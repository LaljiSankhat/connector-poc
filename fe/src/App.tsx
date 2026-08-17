import React, { useState, useEffect } from "react";
import { BrowserRouter as Router, Routes, Route, Navigate } from "react-router-dom";
import { AppShell } from "./components/layout/AppShell";
import { LoginPage } from "./features/auth/LoginPage";
import { ActivityPage } from "./features/activity/ActivityPage";
import { UsersPage } from "./features/users/UsersPage";
import { LogsPage } from "./features/logs/LogsPage";
import { ConnectionsTable } from "./features/activity/ConnectionsTable";
import { activityApi } from "./api/activity.api";
import type { ConnectionActivity } from "./lib/types";
import { Card } from "./components/ui/Card";
import { Spinner } from "./components/ui/Spinner";

const ConnectionsPageWrapper: React.FC = () => {
  const [connections, setConnections] = useState<ConnectionActivity[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    activityApi.getConnections().then((data) => {
      setConnections(data);
      setLoading(false);
    });
  }, []);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
      <div>
        <h2 style={{ fontSize: "1.25rem", fontWeight: 700, color: "var(--text-primary)" }}>OAuth Connections Monitor</h2>
        <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>
          View all active Google and Outlook OAuth connections stored in database
        </p>
      </div>

      <Card>
        {loading ? (
          <div style={{ padding: "40px", textAlign: "center" }}>
            <Spinner size={32} />
          </div>
        ) : (
          <ConnectionsTable connections={connections} />
        )}
      </Card>
    </div>
  );
};

export const App: React.FC = () => {
  const [secret, setSecret] = useState<string | null>(null);

  useEffect(() => {
    const stored = localStorage.getItem("admin_secret");
    if (stored) {
      setSecret(stored);
    }
  }, []);

  const handleLogout = () => {
    localStorage.removeItem("admin_secret");
    setSecret(null);
  };

  if (!secret) {
    return <LoginPage onLoginSuccess={(s) => setSecret(s)} />;
  }

  return (
    <Router>
      <Routes>
        <Route
          path="/"
          element={
            <AppShell title="Dashboard Overview" onLogout={handleLogout}>
              <ActivityPage />
            </AppShell>
          }
        />
        <Route
          path="/users"
          element={
            <AppShell title="Allowed Users" onLogout={handleLogout}>
              <UsersPage />
            </AppShell>
          }
        />
        <Route
          path="/logs"
          element={
            <AppShell title="API Request Logs" onLogout={handleLogout}>
              <LogsPage />
            </AppShell>
          }
        />
        <Route
          path="/connections"
          element={
            <AppShell title="OAuth Connections" onLogout={handleLogout}>
              <ConnectionsPageWrapper />
            </AppShell>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Router>
  );
};

export default App;
