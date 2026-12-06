import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { createPlayer, fetchPlayers } from '../api/players.ts'

export function usePlayers(search: string) {
  return useQuery({
    queryKey: ['players', search],
    queryFn: () => fetchPlayers(search),
  })
}

export function useCreatePlayer() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: createPlayer,
    // po dodaniu odświeżamy każdą listę zawodników (także z innym wyszukiwaniem)
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['players'] }),
  })
}
