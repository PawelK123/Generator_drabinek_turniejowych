import { useQuery } from '@tanstack/react-query'
import { apiFetch } from '../api/client.ts'

// Sprawdza co 15 sekund, czy backend (i jego baza) odpowiada.
export function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: () => apiFetch<{ status: string; database: string }>('/health'),
    refetchInterval: 15_000,
    retry: false,
  })
}
