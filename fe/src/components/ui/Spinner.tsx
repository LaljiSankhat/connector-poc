import React from "react";

export const Spinner: React.FC<{ size?: number }> = ({ size = 28 }) => {
  return (
    <div style={{ display: "inline-flex", alignItems: "center", justifyContent: "center" }}>
      <div
        style={{
          width: size,
          height: size,
          borderRadius: "50%",
          border: "3px solid rgba(124, 58, 237, 0.2)",
          borderTopColor: "var(--accent-purple)",
          borderRightColor: "var(--accent-cyan)",
          animation: "spin 0.8s cubic-bezier(0.5, 0.1, 0.5, 0.9) infinite",
          boxShadow: "0 0 16px rgba(124, 58, 237, 0.3)",
        }}
      />
    </div>
  );
};
