import React, { useState, useEffect } from "react";
import { Modal } from "../../components/ui/Modal";
import { Input } from "../../components/ui/Input";
import { Button } from "../../components/ui/Button";
import type { AllowedUser, AllowedUserUpdate } from "../../lib/types";

interface EditUserModalProps {
  user: AllowedUser | null;
  onClose: () => void;
  onUpdate: (email: string, data: AllowedUserUpdate) => Promise<void>;
}

export const EditUserModal: React.FC<EditUserModalProps> = ({ user, onClose, onUpdate }) => {
  const [notes, setNotes] = useState("");
  const [isActive, setIsActive] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (user) {
      setNotes(user.notes || "");
      setIsActive(user.is_active ?? user.isActive ?? true);
    }
  }, [user]);

  if (!user) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await onUpdate(user.email, { notes: notes.trim() || undefined, isActive });
      onClose();
    } catch (err: any) {
      setError(err?.response?.data?.error?.message || "Failed to update user");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal isOpen={!!user} onClose={onClose} title={`Edit Allowed User: ${user.email}`}>
      <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
        <Input label="Email" value={user.email} disabled style={{ opacity: 0.6 }} />

        <Input
          label="Notes / Description"
          placeholder="e.g. Added for staging tests"
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />

        <div style={{ display: "flex", alignItems: "center", gap: "10px", marginTop: "4px" }}>
          <input
            type="checkbox"
            id="editIsActive"
            checked={isActive}
            onChange={(e) => setIsActive(e.target.checked)}
            style={{ width: "16px", height: "16px", cursor: "pointer" }}
          />
          <label htmlFor="editIsActive" style={{ fontSize: "0.9rem", color: "var(--text-primary)", cursor: "pointer" }}>
            Is Active (User can log in)
          </label>
        </div>

        {error && <span style={{ fontSize: "0.8rem", color: "var(--error)" }}>{error}</span>}

        <div style={{ display: "flex", justifyContent: "flex-end", gap: "12px", marginTop: "12px" }}>
          <Button type="button" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" variant="primary" isLoading={loading}>
            Save Changes
          </Button>
        </div>
      </form>
    </Modal>
  );
};
