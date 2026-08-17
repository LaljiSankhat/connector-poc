import React, { useState, useEffect } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { activityApi } from "../../api/activity.api";
import type { ActivityStats, ConnectionActivity } from "../../lib/types";
import { Card } from "../../components/ui/Card";
import { Spinner } from "../../components/ui/Spinner";
import { StatsCards } from "./StatsCards";
import { ConnectionsTable } from "./ConnectionsTable";

export const ActivityPage: React.FC = () => {
  const [stats, setStats] = useState<ActivityStats | null>(null);
  const [connections, setConnections] = useState<ConnectionActivity[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [statsRes, connRes] = await Promise.all([
        activityApi.getStats(),
        activityApi.getConnections(),
      ]);
      setStats(statsRes);
      setConnections(connRes);
    } catch (err) {
      console.error("Failed to load activity data:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  if (loading) {
    return (
      <div style={{ padding: "80px", textAlign: "center" }}>
        <Spinner size={36} />
      </div>
    );
  }

  const topEndpointsList = stats?.top_endpoints || stats?.topEndpoints || [];
  const chartData = topEndpointsList.map((item) => ({
    name: item.path.length > 24 ? item.path.substring(0, 22) + "..." : item.path,
    fullPath: item.path,
    count: item.count,
  }));

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
      <StatsCards stats={stats} />

      <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: "24px" }}>
        {/* Top Endpoints Chart */}
        <Card title="Top Hit Endpoints" subtitle="Most frequently invoked API routes">
          {chartData.length === 0 ? (
            <div style={{ padding: "40px", textAlign: "center", color: "var(--text-muted)", fontSize: "0.875rem" }}>
              No API request logs captured yet.
            </div>
          ) : (
            <div style={{ width: "100%", height: 240, marginTop: "12px" }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 10, right: 20, left: -20, bottom: 20 }}>
                  <XAxis dataKey="name" stroke="#64748b" fontSize={11} tickLine={false} />
                  <YAxis stroke="#64748b" fontSize={11} tickLine={false} allowDecimals={false} />
                  <Tooltip
                    cursor={{ fill: "rgba(255, 255, 255, 0.04)", rx: 6, ry: 6 }}
                    contentStyle={{
                      backgroundColor: "rgba(15, 17, 28, 0.95)",
                      borderColor: "rgba(255, 255, 255, 0.12)",
                      color: "#f8fafc",
                      borderRadius: "8px",
                      fontSize: "0.825rem",
                      boxShadow: "0 10px 30px rgba(0, 0, 0, 0.5)",
                    }}
                  />
                  <Bar dataKey="count" fill="#6366f1" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        {/* Active Connections Monitor */}
        <Card title="Connected OAuth Accounts" subtitle="Active Google & Outlook credentials linked to CustomGPT">
          <ConnectionsTable connections={connections} />
        </Card>
      </div>
    </div>
  );
};
