import React from "react";
import { ShieldCheck, RefreshCw } from "lucide-react";
import { Button } from "../ui/Button";

interface TopBarProps {
  title: string;
  onRefresh?: () => void;
  isRefreshing?: boolean;
}

export const TopBar: React.FC<TopBarProps> = ({ title, onRefresh, isRefreshing }) => {
  return (
    <header
      style={{
        height: "56px",
        backgroundColor: "rgba(10, 11, 20, 0.6)",
        backdropFilter: "var(--glass-blur)",
        WebkitBackdropFilter: "var(--glass-blur)",
        borderBottom: "1px solid var(--glass-border)",
        padding: "0 28px",
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        position: "sticky",
        top: 0,
        zIndex: 150,
      }}
    >
      <h1 style={{ fontSize: "1.1rem", fontWeight: 700, color: "var(--text-primary)", letterSpacing: "-0.01em" }}>
        {title}
      </h1>

      <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
        {onRefresh && (
          <Button variant="secondary" size="sm" onClick={onRefresh} isLoading={isRefreshing}>
            <RefreshCw size={13} style={{ animation: isRefreshing ? "spin 1s linear infinite" : "none" }} />
            Refresh
          </Button>
        )}

        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "6px",
            padding: "4px 10px",
            backgroundColor: "var(--success-bg)",
            border: "1px solid var(--success-border)",
            borderRadius: "var(--radius-full)",
            fontSize: "0.75rem",
            fontWeight: 600,
            color: "#34d399",
          }}
        >
          <ShieldCheck size={13} />
          Admin Authenticated
        </div>
      </div>
    </header>
  );
};
