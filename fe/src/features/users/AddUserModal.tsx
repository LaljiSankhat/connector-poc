import React, { useState } from "react";
import { Modal } from "../../components/ui/Modal";
import { Input } from "../../components/ui/Input";
import { Button } from "../../components/ui/Button";
import type { AllowedUserCreate } from "../../lib/types";

interface AddUserModalProps {
  isOpen: boolean;
  onClose: () => void;
  onAdd: (data: AllowedUserCreate) => Promise<void>;
}

export const AddUserModal: React.FC<AddUserModalProps> = ({ isOpen, onClose, onAdd }) => {
  const [email, setEmail] = useState("");
  const [notes, setNotes] = useState("");
  const [isActive, setIsActive] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim()) {
      setError("Email address is required");
      return;
    }
    setLoading(true);
    try {
      await onAdd({ email: email.trim(), notes: notes.trim() || undefined, isActive });
      setEmail("");
      setNotes("");
      setIsActive(true);
      setError("");
      onClose();
    } catch (err: any) {
      setError(err?.response?.data?.error?.message || "Failed to add user to allowlist");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Add User to Allowlist">
      <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
        <Input
          label="Email Address"
          placeholder="e.g. user@example.com"
          type="email"
          value={email}
          onChange={(e) => {
            setEmail(e.target.value);
            setError("");
          }}
          error={error}
          required
        />

        <Input
          label="Notes / Reason (Optional)"
          placeholder="e.g. Developer account, Support team"
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />

        <div style={{ display: "flex", alignItems: "center", gap: "10px", marginTop: "4px" }}>
          <input
            type="checkbox"
            id="isActive"
            checked={isActive}
            onChange={(e) => setIsActive(e.target.checked)}
            style={{ width: "16px", height: "16px", cursor: "pointer" }}
          />
          <label htmlFor="isActive" style={{ fontSize: "0.9rem", color: "var(--text-primary)", cursor: "pointer" }}>
            Enable active access immediately
          </label>
        </div>

        <div style={{ display: "flex", justifyContent: "flex-end", gap: "12px", marginTop: "12px" }}>
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" variant="primary" isLoading={loading}>
            Add Allowed User
          </Button>
        </div>
      </form>
    </Modal>
  );
};
