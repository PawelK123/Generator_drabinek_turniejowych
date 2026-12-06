import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { addEntry, deleteTournament, fetchTournament, removeEntry, setSeeds, startTournament } from '../api/tournaments.ts'
import type { Player, SeedingMode, TournamentDetail } from '../types/api.ts'

export function useTournament(id: number) {
  return useQuery({
    queryKey: ['tournament', id],
    queryFn: () => fetchTournament(id),
    enabled: Number.isInteger(id),
  })
}

// Zapisywanie i wypisywanie zawodników. Lista startowa zmienia się od razu (zanim odpowie serwer);
// gdy serwer odrzuci zmianę, wracamy do poprzedniego stanu.
export function useEntryMutations(tournamentId: number) {
  const queryClient = useQueryClient()
  const key = ['tournament', tournamentId]

  const optimistic = async (change: (current: TournamentDetail) => TournamentDetail) => {
    await queryClient.cancelQueries({ queryKey: key })
    const previous = queryClient.getQueryData<TournamentDetail>(key)
    if (previous) queryClient.setQueryData(key, change(previous))
    return { previous }
  }
  const rollback = (_error: unknown, _vars: unknown, context?: { previous?: TournamentDetail }) => {
    if (context?.previous) queryClient.setQueryData(key, context.previous)
  }
  const refresh = () => queryClient.invalidateQueries({ queryKey: key })

  return {
    add: useMutation({
      mutationFn: (player: Player) => addEntry(tournamentId, player.id),
      onMutate: (player) =>
        optimistic((t) => ({
          ...t,
          entries: [
            ...t.entries,
            {
              id: -player.id, // tymczasowe id do czasu odpowiedzi serwera
              seed: null,
              player: {
                id: player.id,
                first_name: player.first_name,
                last_name: player.last_name,
                club: player.club,
                is_archived: player.is_archived,
              },
            },
          ],
        })),
      onError: rollback,
      onSettled: refresh,
    }),
    remove: useMutation({
      mutationFn: (playerId: number) => removeEntry(tournamentId, playerId),
      onMutate: (playerId) =>
        optimistic((t) => ({ ...t, entries: t.entries.filter((e) => e.player.id !== playerId) })),
      onError: rollback,
      onSettled: refresh,
    }),
  }
}

// Start turnieju. Przy rozstawieniu ręcznym najpierw zapisujemy kolejność z listy startowej.
export function useStartTournament(tournamentId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ mode, order }: { mode: SeedingMode; order: number[] }) => {
      if (mode === 'manual') await setSeeds(tournamentId, order)
      return startTournament(tournamentId, mode)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tournament', tournamentId] })
      queryClient.invalidateQueries({ queryKey: ['tournaments'] })
    },
  })
}

export function useDeleteTournament(tournamentId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => deleteTournament(tournamentId),
    onSuccess: () => {
      // usunięty turniej nie może się już pobrać (404), więc wyrzucamy go z pamięci podręcznej
      queryClient.removeQueries({ queryKey: ['tournament', tournamentId] })
      queryClient.invalidateQueries({ queryKey: ['tournaments'] })
    },
  })
}
