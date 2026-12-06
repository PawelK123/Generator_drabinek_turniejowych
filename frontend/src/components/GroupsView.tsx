import { Paper, SimpleGrid, Stack, Table, Text } from '@mantine/core'
import type { Group, GroupStanding, Match } from '../types/api.ts'
import { MatchCard } from './MatchCard.tsx'
import { PlayerName } from './PlayerName.tsx'

interface Props {
  groups: Group[] // grupy jednego etapu
  standings: GroupStanding[]
  matches: Match[] // mecze jednego etapu
  names: Map<number, string>
  clubs?: Map<number, string | null>
  seeds?: Map<number, number | null>
  onSelectMatch?: (match: Match) => void
}

const signed = (n: number) => (n > 0 ? `+${n}` : String(n))

// Dla każdej grupy: tabela (punkty, sety, małe punkty) i lista jej meczów.
export function GroupsView({ groups, standings, matches, names, clubs, seeds, onSelectMatch }: Props) {
  if (groups.length === 0) return <Text c="dimmed">Brak grup.</Text>

  return (
    <SimpleGrid cols={{ base: 1, md: groups.length > 1 ? 2 : 1 }} spacing="lg" style={{ alignItems: 'start' }}>
      {groups.map((group) => {
        const rows = standings.find((s) => s.group_id === group.id)?.rows ?? []
        const groupMatches = matches
          .filter((m) => m.group_id === group.id)
          .sort((a, b) => a.round - b.round || a.position - b.position)

        return (
          <Paper key={group.id} p="lg" radius="xl" bg="var(--surface)">
            <Text fz="1.5rem" ff="var(--font-display)" mb="sm">
              {group.name}
            </Text>

            <Table.ScrollContainer minWidth={420}>
              <Table verticalSpacing="xs" horizontalSpacing="xs" withRowBorders={false}>
                <Table.Thead>
                  <Table.Tr>
                    <Table.Th w={32}>#</Table.Th>
                    <Table.Th>Zawodnik</Table.Th>
                    <Table.Th ta="right">M</Table.Th>
                    <Table.Th ta="right">Pkt</Table.Th>
                    <Table.Th ta="right">Sety</Table.Th>
                    <Table.Th ta="right">Małe pkt</Table.Th>
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {rows.map((row) => (
                    <Table.Tr key={row.player_id}>
                      <Table.Td c="dimmed">{row.place}</Table.Td>
                      <Table.Td fw={500}>
                        <PlayerName
                          name={names.get(row.player_id) ?? `Zawodnik ${row.player_id}`}
                          club={clubs?.get(row.player_id)}
                          seed={seeds?.get(row.player_id)}
                          color="#d6d6d6"
                        />
                      </Table.Td>
                      <Table.Td ta="right">{row.played}</Table.Td>
                      <Table.Td ta="right" fw={700} c="var(--accent)">
                        {row.points}
                      </Table.Td>
                      <Table.Td ta="right">
                        {row.sets_won}:{row.sets_lost}
                      </Table.Td>
                      <Table.Td ta="right">{signed(row.small_points_diff)}</Table.Td>
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            </Table.ScrollContainer>

            <Text fz="1.1rem" ff="var(--font-display)" mt="lg" mb="xs">
              Mecze
            </Text>
            <Stack gap="xs">
              {groupMatches.map((m) => (
                <MatchCard key={m.id} match={m} names={names} clubs={clubs} seeds={seeds} onSelect={onSelectMatch} />
              ))}
            </Stack>
          </Paper>
        )
      })}
    </SimpleGrid>
  )
}
