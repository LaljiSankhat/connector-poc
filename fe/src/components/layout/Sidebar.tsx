import React from "react";
import { NavLink } from "react-router-dom";
import { LayoutDashboard, Users, FileText, Link2, LogOut } from "lucide-react";

interface SidebarProps {
  onLogout: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ onLogout }) => {
  const navItems = [
    { path: "/", label: "Dashboard", icon: <LayoutDashboard size={16} /> },
    { path: "/users", label: "Allowed Users", icon: <Users size={16} /> },
    { path: "/logs", label: "API Logs", icon: <FileText size={16} /> },
    { path: "/connections", label: "Connections", icon: <Link2 size={16} /> },
  ];

  return (
    <aside
      style={{
        width: "210px",
        flexShrink: 0,
        backgroundColor: "rgba(10, 11, 20, 0.8)",
        backdropFilter: "var(--glass-blur)",
        WebkitBackdropFilter: "var(--glass-blur)",
        borderRight: "1px solid var(--glass-border)",
        display: "flex",
        flexDirection: "column",
        height: "100vh",
        zIndex: 200,
      }}
    >
      {/* Sleek Enterprise Logo Header */}
      <div
        style={{
          padding: "18px 20px",
          display: "flex",
          alignItems: "center",
          gap: "10px",
          borderBottom: "1px solid var(--glass-border)",
        }}
      >
        <div
          style={{
            width: "28px",
            height: "28px",
            borderRadius: "6px",
            backgroundColor: "rgba(99, 102, 241, 0.12)",
            border: "1px solid rgba(99, 102, 241, 0.35)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M12 2L2 7L12 12L22 7L12 2Z" stroke="#6366f1" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M2 17L12 22L22 17" stroke="#6366f1" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M2 12L12 17L22 12" stroke="#6366f1" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" opacity="0.6" />
          </svg>
        </div>

        <div>
          <h2 style={{ fontSize: "0.925rem", fontWeight: 700, color: "var(--text-primary)", letterSpacing: "-0.01em" }}>
            CustomGPT
          </h2>
          <span style={{ fontSize: "0.65rem", color: "var(--text-muted)", fontWeight: 500, letterSpacing: "0.04em", textTransform: "uppercase" }}>
            Admin Console
          </span>
        </div>
      </div>

      {/* Navigation Links */}
      <nav style={{ flex: 1, padding: "14px 8px", display: "flex", flexDirection: "column", gap: "2px" }}>
        {navItems.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            style={({ isActive }) => ({
              display: "flex",
              alignItems: "center",
              gap: "10px",
              padding: "8px 12px",
              borderRadius: "var(--radius-sm)",
              fontSize: "0.85rem",
              fontWeight: isActive ? 600 : 500,
              color: isActive ? "#ffffff" : "var(--text-secondary)",
              backgroundColor: isActive ? "rgba(99, 102, 241, 0.12)" : "transparent",
              borderLeft: isActive ? "3px solid var(--accent-primary)" : "3px solid transparent",
              transition: "all 0.15s ease",
            })}
          >
            {item.icon}
            {item.label}
          </NavLink>
        ))}
      </nav>

      {/* Logout Button */}
      <div style={{ padding: "12px 8px", borderTop: "1px solid var(--glass-border)" }}>
        <button
          onClick={onLogout}
          style={{
            width: "100%",
            display: "flex",
            alignItems: "center",
            gap: "10px",
            padding: "8px 12px",
            borderRadius: "var(--radius-sm)",
            fontSize: "0.825rem",
            fontWeight: 500,
            color: "var(--text-secondary)",
            backgroundColor: "rgba(255, 255, 255, 0.03)",
            border: "1px solid var(--glass-border)",
            transition: "all 0.15s ease",
          }}
          onMouseEnter={(e) => {
            e.currentTarget.style.backgroundColor = "rgba(239, 68, 68, 0.12)";
            e.currentTarget.style.color = "#f87171";
            e.currentTarget.style.borderColor = "rgba(239, 68, 68, 0.3)";
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.backgroundColor = "rgba(255, 255, 255, 0.03)";
            e.currentTarget.style.color = "var(--text-secondary)";
            e.currentTarget.style.borderColor = "var(--glass-border)";
          }}
        >
          <LogOut size={15} />
          Logout
        </button>
      </div>
    </aside>
  );
};
