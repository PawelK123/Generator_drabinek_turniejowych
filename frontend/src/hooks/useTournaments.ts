import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { createTournament, fetchTournaments } from '../api/tournaments.ts'

export function useTournaments() {
  return useQuery({ queryKey: ['tournaments'], queryFn: fetchTournaments })
}

export function useCreateTournament() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: createTournament,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['tournaments'] }),
  })
}
