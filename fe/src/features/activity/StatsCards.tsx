import React from "react";
import { Users, Link2, Activity } from "lucide-react";
import { Card } from "../../components/ui/Card";
import type { ActivityStats } from "../../lib/types";

interface StatsCardsProps {
  stats: ActivityStats | null;
}

export const StatsCards: React.FC<StatsCardsProps> = ({ stats }) => {
  if (!stats) return null;

  const activeUsers = stats.active_allowed_users ?? stats.activeAllowedUsers ?? 0;
  const totalUsers = stats.total_allowed_users ?? stats.totalAllowedUsers ?? 0;
  const totalConns = stats.total_oauth_connections ?? stats.totalOauthConnections ?? 0;
  const gmailConns = stats.gmail_connections ?? stats.gmailConnections ?? 0;
  const outlookConns = stats.outlook_connections ?? stats.outlookConnections ?? 0;
  const reqsToday = stats.requests_today ?? stats.requestsToday ?? 0;
  const totalReqs = stats.total_requests ?? stats.totalRequests ?? 0;

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: "16px" }}>
      {/* Card 1: Allowed Users */}
      <Card>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <div>
            <span style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.04em" }}>
              Allowed Users
            </span>
            <h3 style={{ fontSize: "1.75rem", fontWeight: 700, color: "var(--text-primary)", marginTop: "4px", letterSpacing: "-0.02em" }}>
              {activeUsers}{" "}
              <span style={{ fontSize: "0.9rem", color: "var(--text-muted)", fontWeight: 500 }}>
                / {totalUsers}
              </span>
            </h3>
          </div>
          <div
            style={{
              width: "42px",
              height: "42px",
              borderRadius: "var(--radius-sm)",
              backgroundColor: "rgba(99, 102, 241, 0.1)",
              border: "1px solid rgba(99, 102, 241, 0.25)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#818cf8",
            }}
          >
            <Users size={20} />
          </div>
        </div>
      </Card>

      {/* Card 2: Active OAuth Connections */}
      <Card>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <div>
            <span style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.04em" }}>
              OAuth Connections
            </span>
            <h3 style={{ fontSize: "1.75rem", fontWeight: 700, color: "var(--text-primary)", marginTop: "4px", letterSpacing: "-0.02em" }}>
              {totalConns}
            </h3>
            <span style={{ fontSize: "0.75rem", color: "var(--text-secondary)", marginTop: "2px", display: "block" }}>
              Gmail: <strong style={{ color: "var(--text-primary)" }}>{gmailConns}</strong> | Outlook: <strong style={{ color: "var(--text-primary)" }}>{outlookConns}</strong>
            </span>
          </div>
          <div
            style={{
              width: "42px",
              height: "42px",
              borderRadius: "var(--radius-sm)",
              backgroundColor: "rgba(59, 130, 246, 0.1)",
              border: "1px solid rgba(59, 130, 246, 0.25)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#60a5fa",
            }}
          >
            <Link2 size={20} />
          </div>
        </div>
      </Card>

      {/* Card 3: Requests Today */}
      <Card>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <div>
            <span style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.04em" }}>
              Requests Today
            </span>
            <h3 style={{ fontSize: "1.75rem", fontWeight: 700, color: "var(--text-primary)", marginTop: "4px", letterSpacing: "-0.02em" }}>
              {reqsToday}
            </h3>
            <span style={{ fontSize: "0.75rem", color: "var(--text-secondary)", marginTop: "2px", display: "block" }}>
              Total Requests: <strong>{totalReqs}</strong>
            </span>
          </div>
          <div
            style={{
              width: "42px",
              height: "42px",
              borderRadius: "var(--radius-sm)",
              backgroundColor: "rgba(16, 185, 129, 0.1)",
              border: "1px solid rgba(16, 185, 129, 0.25)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#34d399",
            }}
          >
            <Activity size={20} />
          </div>
        </div>
      </Card>
    </div>
  );
};
