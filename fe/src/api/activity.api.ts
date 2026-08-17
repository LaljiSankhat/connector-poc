import { apiClient } from "./client";
import type { ActivityStats, ConnectionActivity, BaseResponse } from "../lib/types";

export const activityApi = {
  getConnections: async (): Promise<ConnectionActivity[]> => {
    const response = await apiClient.get<BaseResponse<ConnectionActivity[]>>("/admin/activity/connections");
    return response.data.data;
  },

  getStats: async (): Promise<ActivityStats> => {
    const response = await apiClient.get<BaseResponse<ActivityStats>>("/admin/activity/stats");
    return response.data.data;
  },
};
