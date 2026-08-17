import { apiClient } from "./client";
import type { ApiLogList, ApiLogStats, BaseResponse } from "../lib/types";

export interface LogFilterParams {
  page?: number;
  limit?: number;
  method?: string;
  statusCode?: number;
  path?: string;
  userId?: string;
  provider?: string;
}

export const logsApi = {
  getLogs: async (params?: LogFilterParams): Promise<ApiLogList> => {
    const response = await apiClient.get<BaseResponse<ApiLogList>>("/admin/logs", { params });
    return response.data.data;
  },

  getStats: async (): Promise<ApiLogStats> => {
    const response = await apiClient.get<BaseResponse<ApiLogStats>>("/admin/logs/stats");
    return response.data.data;
  },

  clearLogs: async (): Promise<void> => {
    await apiClient.delete("/admin/logs");
  },
};
