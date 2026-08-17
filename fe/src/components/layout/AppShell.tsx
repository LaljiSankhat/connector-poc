import React from "react";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";

interface AppShellProps {
  title: string;
  children: React.ReactNode;
  onLogout: () => void;
  onRefresh?: () => void;
  isRefreshing?: boolean;
}

export const AppShell: React.FC<AppShellProps> = ({
  title,
  children,
  onLogout,
  onRefresh,
  isRefreshing,
}) => {
  return (
    <div
      style={{
        display: "flex",
        height: "100vh",
        width: "100vw",
        overflow: "hidden",
        backgroundColor: "var(--bg-primary)",
        position: "relative",
      }}
    >
      <Sidebar onLogout={onLogout} />
      <div
        style={{
          flex: 1,
          display: "flex",
          flexDirection: "column",
          height: "100vh",
          minWidth: 0,
          overflow: "hidden",
        }}
      >
        <TopBar title={title} onRefresh={onRefresh} isRefreshing={isRefreshing} />
        <main
          style={{
            padding: "32px",
            flex: 1,
            overflowY: "auto",
            position: "relative",
            zIndex: 10,
          }}
        >
          {children}
        </main>
      </div>
    </div>
  );
};
