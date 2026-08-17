import React from "react";

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  helperText?: string;
}

export const Input: React.FC<InputProps> = ({ label, error, helperText, style, ...props }) => {
  const [isFocused, setIsFocused] = React.useState(false);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "6px", width: "100%" }}>
      {label && <label style={{ fontSize: "0.85rem", fontWeight: 600, color: "var(--text-secondary)" }}>{label}</label>}
      <input
        onFocus={() => setIsFocused(true)}
        onBlur={() => setIsFocused(false)}
        style={{
          width: "100%",
          padding: "10px 16px",
          backgroundColor: "rgba(255, 255, 255, 0.03)",
          backdropFilter: "var(--glass-blur)",
          WebkitBackdropFilter: "var(--glass-blur)",
          border: error
            ? "1px solid var(--error)"
            : isFocused
            ? "1px solid var(--accent-purple)"
            : "1px solid var(--glass-border)",
          borderRadius: "var(--radius-sm)",
          color: "var(--text-primary)",
          fontSize: "0.9rem",
          outline: "none",
          boxShadow: error
            ? "0 0 12px rgba(239, 68, 68, 0.3)"
            : isFocused
            ? "0 0 16px var(--accent-purple-glow), inset 0 1px 0 rgba(255,255,255,0.1)"
            : "inset 0 1px 0 rgba(255,255,255,0.04)",
          transition: "all 0.2s cubic-bezier(0.16, 1, 0.3, 1)",
          ...style,
        }}
        {...props}
      />
      {error && <span style={{ fontSize: "0.775rem", color: "var(--error)", fontWeight: 500 }}>{error}</span>}
      {helperText && !error && <span style={{ fontSize: "0.775rem", color: "var(--text-muted)" }}>{helperText}</span>}
    </div>
  );
};
