import { useQuery } from "@tanstack/react-query";

import { api, type Health } from "../../lib/api/client";

async function fetchHealth(): Promise<Health> {
  const { data, error, response } = await api.GET("/api/v1/health");
  if (data) return data;
  // A 503 still carries a valid report that says which dependency is down.
  if (response.status === 503) return error;
  throw new Error(`Health request failed with status ${String(response.status)}`);
}

export function useHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
    refetchInterval: 15_000,
  });
}
