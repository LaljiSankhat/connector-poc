import React from "react";

interface BadgeProps {
  children: React.ReactNode;
  variant?: "success" | "error" | "warning" | "info" | "neutral" | "gmail" | "outlook";
  size?: "sm" | "md";
}

export const Badge: React.FC<BadgeProps> = ({ children, variant = "neutral", size = "sm" }) => {
  const styles: Record<string, React.CSSProperties> = {
    badge: {
      display: "inline-flex",
      alignItems: "center",
      gap: "4px",
      borderRadius: "var(--radius-full)",
      fontWeight: 600,
      fontSize: size === "sm" ? "0.7rem" : "0.775rem",
      padding: size === "sm" ? "2px 8px" : "4px 12px",
      textTransform: "uppercase",
      letterSpacing: "0.03em",
      width: "fit-content",
    },
    success: {
      backgroundColor: "var(--success-bg)",
      color: "#34d399",
      border: "1px solid var(--success-border)",
    },
    error: {
      backgroundColor: "var(--error-bg)",
      color: "#f87171",
      border: "1px solid var(--error-border)",
    },
    warning: {
      backgroundColor: "var(--warning-bg)",
      color: "#fbbf24",
      border: "1px solid var(--warning-border)",
    },
    info: {
      backgroundColor: "var(--info-bg)",
      color: "#60a5fa",
      border: "1px solid var(--info-border)",
    },
    neutral: {
      backgroundColor: "rgba(255, 255, 255, 0.05)",
      color: "var(--text-secondary)",
      border: "1px solid var(--glass-border)",
    },
    gmail: {
      backgroundColor: "rgba(239, 68, 68, 0.1)",
      color: "#f87171",
      border: "1px solid rgba(239, 68, 68, 0.25)",
    },
    outlook: {
      backgroundColor: "rgba(59, 130, 246, 0.1)",
      color: "#60a5fa",
      border: "1px solid rgba(59, 130, 246, 0.25)",
    },
  };

  return <span style={{ ...styles.badge, ...styles[variant] }}>{children}</span>;
};
