import React from "react";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "danger" | "ghost";
  size?: "sm" | "md" | "lg";
  icon?: React.ReactNode;
  isLoading?: boolean;
}

export const Button: React.FC<ButtonProps> = ({
  children,
  variant = "primary",
  size = "md",
  icon,
  isLoading,
  disabled,
  style,
  ...props
}) => {
  const [isHovered, setIsHovered] = React.useState(false);

  const baseStyle: React.CSSProperties = {
    display: "inline-flex",
    alignItems: "center",
    justifyContent: "center",
    gap: "6px",
    borderRadius: "var(--radius-sm)",
    fontWeight: 600,
    fontSize: size === "sm" ? "0.8rem" : size === "lg" ? "0.95rem" : "0.85rem",
    padding: size === "sm" ? "6px 12px" : size === "lg" ? "10px 20px" : "8px 16px",
    transition: "all 0.15s ease",
    opacity: disabled || isLoading ? 0.6 : 1,
    cursor: disabled || isLoading ? "not-allowed" : "pointer",
    position: "relative",
    overflow: "hidden",
  };

  const variantStyles: Record<string, React.CSSProperties> = {
    primary: {
      backgroundColor: isHovered ? "var(--accent-primary-hover)" : "var(--accent-primary)",
      color: "#ffffff",
      border: "1px solid rgba(255, 255, 255, 0.1)",
      boxShadow: isHovered ? "var(--shadow-accent)" : "none",
    },
    secondary: {
      backgroundColor: isHovered ? "rgba(255, 255, 255, 0.08)" : "rgba(255, 255, 255, 0.04)",
      color: "var(--text-primary)",
      border: "1px solid var(--glass-border)",
    },
    danger: {
      backgroundColor: isHovered ? "#dc2626" : "rgba(239, 68, 68, 0.15)",
      color: isHovered ? "#ffffff" : "#f87171",
      border: "1px solid rgba(239, 68, 68, 0.3)",
    },
    ghost: {
      backgroundColor: isHovered ? "rgba(255, 255, 255, 0.05)" : "transparent",
      color: isHovered ? "var(--text-primary)" : "var(--text-secondary)",
    },
  };

  return (
    <button
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      disabled={disabled || isLoading}
      style={{ ...baseStyle, ...variantStyles[variant], ...style }}
      {...props}
    >
      {isLoading ? (
        <span
          style={{
            width: "13px",
            height: "13px",
            border: "2px solid rgba(255,255,255,0.3)",
            borderTopColor: "#fff",
            borderRadius: "50%",
            animation: "spin 0.8s linear infinite",
          }}
        />
      ) : (
        icon
      )}
      {children}
    </button>
  );
};
