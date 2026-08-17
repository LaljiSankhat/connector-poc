import React, { useState } from "react";
import { KeyRound, ShieldAlert, Bot } from "lucide-react";
import { Card } from "../../components/ui/Card";
import { Input } from "../../components/ui/Input";
import { Button } from "../../components/ui/Button";

interface LoginPageProps {
  onLoginSuccess: (secret: string) => void;
}

export const LoginPage: React.FC<LoginPageProps> = ({ onLoginSuccess }) => {
  const [secret, setSecret] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!secret.trim()) {
      setError("Please enter the admin secret key");
      return;
    }
    setLoading(true);
    localStorage.setItem("admin_secret", secret.trim());
    onLoginSuccess(secret.trim());
  };

  return (
    <div
      style={{
        display: "flex",
        minHeight: "100vh",
        alignItems: "center",
        justifyContent: "center",
        backgroundColor: "var(--bg-primary)",
        padding: "20px",
        position: "relative",
        overflow: "hidden",
      }}
    >
      {/* Floating Liquid Glass Orbs */}
      <div
        style={{
          position: "absolute",
          width: "400px",
          height: "400px",
          borderRadius: "50%",
          background: "radial-gradient(circle, rgba(124, 58, 237, 0.35) 0%, transparent 70%)",
          top: "10%",
          left: "15%",
          filter: "blur(60px)",
          animation: "orbFloat1 16s ease-in-out infinite",
          pointerEvents: "none",
        }}
      />
      <div
        style={{
          position: "absolute",
          width: "450px",
          height: "450px",
          borderRadius: "50%",
          background: "radial-gradient(circle, rgba(6, 182, 212, 0.3) 0%, transparent 70%)",
          bottom: "10%",
          right: "15%",
          filter: "blur(70px)",
          animation: "orbFloat2 20s ease-in-out infinite",
          pointerEvents: "none",
        }}
      />
      <div
        style={{
          position: "absolute",
          width: "300px",
          height: "300px",
          borderRadius: "50%",
          background: "radial-gradient(circle, rgba(236, 72, 153, 0.25) 0%, transparent 70%)",
          top: "50%",
          left: "50%",
          transform: "translate(-50%, -50%)",
          filter: "blur(80px)",
          animation: "orbFloat3 14s ease-in-out infinite",
          pointerEvents: "none",
        }}
      />

      <div style={{ width: "100%", maxWidth: "440px", position: "relative", zIndex: 10 }}>
        {/* Brand Title */}
        <div style={{ textAlign: "center", marginBottom: "32px" }}>
          <div
            style={{
              width: "64px",
              height: "64px",
              margin: "0 auto 20px",
              borderRadius: "var(--radius-lg)",
              background: "linear-gradient(135deg, #7c3aed, #06b6d4, #ec4899)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#ffffff",
              boxShadow: "0 8px 32px rgba(124, 58, 237, 0.5)",
              animation: "glowPulse 3s infinite ease-in-out",
            }}
          >
            <Bot size={36} />
          </div>
          <h1
            style={{
              fontSize: "1.75rem",
              fontWeight: 800,
              background: "linear-gradient(135deg, #ffffff, #94a3b8)",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
              letterSpacing: "-0.02em",
            }}
          >
            CustomGPT Admin
          </h1>
          <p style={{ fontSize: "0.9rem", color: "var(--text-secondary)", marginTop: "6px" }}>
            Enter your admin secret key to unlock monitoring & controls
          </p>
        </div>

        <Card style={{ padding: "32px" }} glow="purple">
          <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
            <Input
              type="password"
              label="Admin Secret Key"
              placeholder="Enter secret key (e.g. admin123)"
              value={secret}
              onChange={(e) => {
                setSecret(e.target.value);
                setError("");
              }}
              error={error}
              autoFocus
            />

            <Button type="submit" variant="primary" size="lg" isLoading={loading} style={{ width: "100%" }}>
              <KeyRound size={18} />
              Unlock Dashboard
            </Button>
          </form>

          <div
            style={{
              marginTop: "24px",
              padding: "14px 16px",
              borderRadius: "var(--radius-sm)",
              backgroundColor: "rgba(6, 182, 212, 0.1)",
              border: "1px solid rgba(6, 182, 212, 0.25)",
              display: "flex",
              alignItems: "flex-start",
              gap: "12px",
              fontSize: "0.825rem",
              color: "#38bdf8",
              backdropFilter: "blur(12px)",
            }}
          >
            <ShieldAlert size={20} style={{ flexShrink: 0, marginTop: "2px" }} />
            <div>
              Key is validated against <code>CUSTOM_OAUTH_ADMIN_KEY</code> in backend <code>.env</code>.
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
};
