import React, { useState, useEffect } from "react";
import { UserPlus, Edit2, Trash2, CheckCircle2, XCircle } from "lucide-react";
import { usersApi } from "../../api/users.api";
import type { AllowedUser, AllowedUserCreate, AllowedUserUpdate } from "../../lib/types";
import { formatDate } from "../../lib/dateUtils";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Input } from "../../components/ui/Input";
import { Badge } from "../../components/ui/Badge";
import { Spinner } from "../../components/ui/Spinner";
import { AddUserModal } from "./AddUserModal";
import { EditUserModal } from "./EditUserModal";

export const UsersPage: React.FC = () => {
  const [users, setUsers] = useState<AllowedUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [isAddOpen, setIsAddOpen] = useState(false);
  const [editingUser, setEditingUser] = useState<AllowedUser | null>(null);

  const fetchUsers = async () => {
    setLoading(true);
    try {
      const data = await usersApi.listUsers();
      setUsers(data);
    } catch (err) {
      console.error("Failed to load users:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  const handleAddUser = async (data: AllowedUserCreate) => {
    await usersApi.addUser(data);
    await fetchUsers();
  };

  const handleUpdateUser = async (email: string, data: AllowedUserUpdate) => {
    await usersApi.updateUser(email, data);
    await fetchUsers();
  };

  const handleDeleteUser = async (email: string) => {
    if (window.confirm(`Are you sure you want to remove ${email} from the allowlist?`)) {
      try {
        await usersApi.deleteUser(email);
        await fetchUsers();
      } catch (err) {
        alert("Failed to delete user from allowlist");
      }
    }
  };

  const filteredUsers = users.filter(
    (u) =>
      u.email.toLowerCase().includes(search.toLowerCase()) ||
      (u.notes && u.notes.toLowerCase().includes(search.toLowerCase()))
  );

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>
          Grant or restrict email accounts allowed to authenticate with CustomGPT
        </p>
        <Button variant="primary" icon={<UserPlus size={15} />} onClick={() => setIsAddOpen(true)}>
          Add Allowed User
        </Button>
      </div>

      <Card>
        <div style={{ marginBottom: "16px", maxWidth: "340px" }}>
          <Input
            placeholder="Search by email address or notes..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        {loading ? (
          <div style={{ padding: "60px", textAlign: "center" }}>
            <Spinner size={32} />
          </div>
        ) : filteredUsers.length === 0 ? (
          <div style={{ padding: "40px", textAlign: "center", color: "var(--text-muted)", fontSize: "0.85rem" }}>
            No allowed users found matching your search.
          </div>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "separate", borderSpacing: "0 4px", textAlign: "left", fontSize: "0.85rem" }}>
              <thead>
                <tr style={{ color: "var(--text-muted)", fontSize: "0.7rem", textTransform: "uppercase", letterSpacing: "0.04em" }}>
                  <th style={{ padding: "8px 12px" }}>Email Address</th>
                  <th style={{ padding: "8px 12px" }}>Status</th>
                  <th style={{ padding: "8px 12px" }}>Notes</th>
                  <th style={{ padding: "8px 12px" }}>Added Date (IST)</th>
                  <th style={{ padding: "8px 12px", textAlign: "right" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredUsers.map((user) => {
                  const isActive = user.is_active ?? user.isActive ?? true;
                  const createdAt = user.created_at ?? user.createdAt ?? "";
                  return (
                    <tr
                      key={user.id}
                      style={{
                        backgroundColor: "rgba(255, 255, 255, 0.02)",
                        border: "1px solid var(--glass-border)",
                        borderRadius: "var(--radius-sm)",
                        transition: "all 0.15s ease",
                      }}
                      onMouseEnter={(e) => {
                        e.currentTarget.style.backgroundColor = "rgba(255, 255, 255, 0.05)";
                      }}
                      onMouseLeave={(e) => {
                        e.currentTarget.style.backgroundColor = "rgba(255, 255, 255, 0.02)";
                      }}
                    >
                      <td style={{ padding: "12px", fontWeight: 600, color: "var(--text-primary)" }}>{user.email}</td>
                      <td style={{ padding: "12px" }}>
                        {isActive ? (
                          <Badge variant="success">
                            <CheckCircle2 size={11} /> Active
                          </Badge>
                        ) : (
                          <Badge variant="error">
                            <XCircle size={11} /> Disabled
                          </Badge>
                        )}
                      </td>
                      <td style={{ padding: "12px", color: "var(--text-secondary)" }}>{user.notes || "—"}</td>
                      <td style={{ padding: "12px", color: "var(--text-muted)", fontSize: "0.8rem" }}>{formatDate(createdAt)}</td>
                      <td style={{ padding: "12px", textAlign: "right" }}>
                        <div style={{ display: "inline-flex", gap: "6px" }}>
                          <Button variant="secondary" size="sm" onClick={() => setEditingUser(user)}>
                            <Edit2 size={13} />
                          </Button>
                          <Button variant="danger" size="sm" onClick={() => handleDeleteUser(user.email)}>
                            <Trash2 size={13} />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <AddUserModal isOpen={isAddOpen} onClose={() => setIsAddOpen(false)} onAdd={handleAddUser} />
      <EditUserModal user={editingUser} onClose={() => setEditingUser(null)} onUpdate={handleUpdateUser} />
    </div>
  );
};
