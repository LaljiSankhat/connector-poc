import React from "react";
import { Badge } from "../../components/ui/Badge";
import type { ConnectionActivity } from "../../lib/types";
import { formatDate, formatRelativeTime } from "../../lib/dateUtils";

interface ConnectionsTableProps {
  connections: ConnectionActivity[];
}

export const ConnectionsTable: React.FC<ConnectionsTableProps> = ({ connections }) => {
  if (connections.length === 0) {
    return (
      <div style={{ padding: "40px", textAlign: "center", color: "var(--text-muted)" }}>
        No active OAuth connections found in database.
      </div>
    );
  }

  return (
    <div style={{ overflowX: "auto" }}>
      <table style={{ width: "100%", borderCollapse: "separate", borderSpacing: "0 6px", textAlign: "left", fontSize: "0.875rem" }}>
        <thead>
          <tr style={{ color: "var(--text-muted)", fontSize: "0.725rem", textTransform: "uppercase", letterSpacing: "0.05em" }}>
            <th style={{ padding: "8px 16px" }}>App User ID</th>
            <th style={{ padding: "8px 16px" }}>Provider</th>
            <th style={{ padding: "8px 16px" }}>Connected Account Email</th>
            <th style={{ padding: "8px 16px" }}>Last Used (IST)</th>
            <th style={{ padding: "8px 16px" }}>Total Requests</th>
          </tr>
        </thead>
        <tbody>
          {connections.map((conn) => {
            const userId = conn.user_id || conn.userId || "—";
            const email = conn.provider_account_email || conn.providerAccountEmail || "—";
            const lastUsed = conn.last_used_at ?? conn.lastUsedAt;
            const reqCount = conn.request_count ?? conn.requestCount ?? 0;
            return (
              <tr
                key={conn.id}
                style={{
                  backgroundColor: "rgba(255, 255, 255, 0.02)",
                  backdropFilter: "blur(12px)",
                  border: "1px solid var(--glass-border)",
                  borderRadius: "var(--radius-sm)",
                  transition: "all 0.2s cubic-bezier(0.16, 1, 0.3, 1)",
                }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.backgroundColor = "rgba(255, 255, 255, 0.06)";
                  e.currentTarget.style.transform = "translateX(4px)";
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.backgroundColor = "rgba(255, 255, 255, 0.02)";
                  e.currentTarget.style.transform = "translateX(0)";
                }}
              >
                <td style={{ padding: "14px 16px", fontWeight: 700, color: "var(--text-primary)" }}>{userId}</td>
                <td style={{ padding: "14px 16px" }}>
                  <Badge variant={conn.provider === "gmail" ? "gmail" : "outlook"}>
                    {conn.provider}
                  </Badge>
                </td>
                <td style={{ padding: "14px 16px", color: "var(--text-secondary)" }}>{email}</td>
                <td style={{ padding: "14px 16px", color: "var(--text-muted)", fontSize: "0.825rem" }}>
                  {formatRelativeTime(lastUsed)} ({formatDate(lastUsed)})
                </td>
                <td style={{ padding: "14px 16px", fontWeight: 700, color: "var(--accent-cyan)" }}>
                  {reqCount}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
};
