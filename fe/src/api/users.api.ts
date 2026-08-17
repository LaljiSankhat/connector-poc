import { apiClient } from "./client";
import type { AllowedUser, AllowedUserCreate, AllowedUserUpdate, BaseResponse } from "../lib/types";

export const usersApi = {
  listUsers: async (): Promise<AllowedUser[]> => {
    const response = await apiClient.get<BaseResponse<AllowedUser[]>>("/admin/users");
    return response.data.data;
  },

  addUser: async (payload: AllowedUserCreate): Promise<AllowedUser> => {
    const response = await apiClient.post<BaseResponse<AllowedUser>>("/admin/users", payload);
    return response.data.data;
  },

  updateUser: async (email: string, payload: AllowedUserUpdate): Promise<AllowedUser> => {
    const response = await apiClient.patch<BaseResponse<AllowedUser>>(`/admin/users/${encodeURIComponent(email)}`, payload);
    return response.data.data;
  },

  deleteUser: async (email: string): Promise<void> => {
    await apiClient.delete(`/admin/users/${encodeURIComponent(email)}`);
  },
};
