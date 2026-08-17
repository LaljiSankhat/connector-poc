import React from "react";

interface CardProps {
  children: React.ReactNode;
  title?: string;
  subtitle?: string;
  action?: React.ReactNode;
  style?: React.CSSProperties;
  className?: string;
  glow?: string; // Kept for interface compatibility
}

export const Card: React.FC<CardProps> = ({
  children,
  title,
  subtitle,
  action,
  style,
}) => {
  const [isHovered, setIsHovered] = React.useState(false);

  return (
    <div
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      style={{
        backgroundColor: isHovered ? "var(--bg-surface-hover)" : "var(--bg-surface)",
        backdropFilter: "var(--glass-blur)",
        WebkitBackdropFilter: "var(--glass-blur)",
        border: isHovered ? "1px solid var(--glass-border-hover)" : "1px solid var(--glass-border)",
        borderRadius: "var(--radius-md)",
        padding: "20px",
        boxShadow: "var(--shadow-glass)",
        transition: "all 0.2s ease",
        position: "relative",
        overflow: "hidden",
        ...style,
      }}
    >
      {(title || action) && (
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            marginBottom: "16px",
            paddingBottom: "12px",
            borderBottom: "1px solid var(--glass-border)",
          }}
        >
          <div>
            {title && <h3 style={{ fontSize: "0.975rem", fontWeight: 600, color: "var(--text-primary)" }}>{title}</h3>}
            {subtitle && <p style={{ fontSize: "0.8rem", color: "var(--text-secondary)", marginTop: "2px" }}>{subtitle}</p>}
          </div>
          {action && <div>{action}</div>}
        </div>
      )}
      {children}
    </div>
  );
};
