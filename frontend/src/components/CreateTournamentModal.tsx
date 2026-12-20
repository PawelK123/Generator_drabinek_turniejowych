import { Button, Group, Modal, NumberInput, SegmentedControl, Stack, Text, TextInput } from '@mantine/core'
import { useMediaQuery } from '@mantine/hooks'
import { notifications } from '@mantine/notifications'
import { useState, type FormEvent } from 'react'
import { ApiError } from '../api/client.ts'
import { useCreateTournament } from '../hooks/useTournaments.ts'
import type { StageInput } from '../types/api.ts'

type System = StageInput['type'] | 'group_knockout'

interface Props {
  opened: boolean
  onClose: () => void
}

// Okno tworzenia turnieju: pucharowy, grupowy albo grupowo-pucharowy (na telefonie na cały ekran).
export function CreateTournamentModal({ opened, onClose }: Props) {
  const isMobile = useMediaQuery('(max-width: 48em)')
  const createTournament = useCreateTournament()
  const [name, setName] = useState('')
  const [system, setSystem] = useState<System>('knockout')
  const [setsToWin, setSetsToWin] = useState('3')
  const [groups, setGroups] = useState<number | string>(1)
  const [advance, setAdvance] = useState<number | string>(2)
  const [nameError, setNameError] = useState<string>()

  function close() {
    setName('')
    setSystem('knockout')
    setSetsToWin('3')
    setGroups(1)
    setAdvance(2)
    setNameError(undefined)
    onClose()
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    const trimmed = name.trim()
    if (!trimmed) {
      setNameError('Wpisz nazwę turnieju')
      return
    }
    setNameError(undefined)

    const sets = Number(setsToWin)
    const groupCount = Math.max(1, Number(groups) || 1)
    let stages: StageInput[]
    if (system === 'group_knockout') {
      // grupy, a po nich drabinka z najlepszych zawodników z każdej grupy
      stages = [
        { type: 'round_robin', sets_to_win: sets, groups: groupCount, advance: Math.max(1, Number(advance) || 1) },
        { type: 'knockout', sets_to_win: sets },
      ]
    } else if (system === 'round_robin') {
      stages = [{ type: 'round_robin', sets_to_win: sets, groups: groupCount }]
    } else {
      stages = [{ type: 'knockout', sets_to_win: sets }]
    }

    createTournament.mutate(
      { name: trimmed, stages },
      {
        onSuccess: () => {
          notifications.show({ title: 'Utworzono turniej', message: trimmed })
          close()
        },
        onError: (error) => {
          const message = error instanceof ApiError ? error.message : 'Nie udało się utworzyć turnieju'
          notifications.show({ title: 'Błąd', message, color: 'red' })
        },
      },
    )
  }

  return (
    <Modal opened={opened} onClose={close} title="Nowy turniej" fullScreen={isMobile} centered>
      <form onSubmit={submit}>
        <Stack gap="md">
          <TextInput
            label="Nazwa"
            placeholder="Puchar Mikołajkowy"
            value={name}
            onChange={(e) => {
              setName(e.currentTarget.value)
              setNameError(undefined)
            }}
            error={nameError}
            data-autofocus
          />

          <Stack gap={6}>
            <Text size="sm" fw={500}>
              System rozgrywek
            </Text>
            <SegmentedControl
              fullWidth
              value={system}
              onChange={(value) => setSystem(value as System)}
              data={[
                { label: 'Pucharowy', value: 'knockout' },
                { label: 'Grupowy', value: 'round_robin' },
                { label: 'Grupy + puchar', value: 'group_knockout' },
              ]}
            />
          </Stack>

          <Stack gap={6}>
            <Text size="sm" fw={500}>
              Mecz do wygranych setów
            </Text>
            <SegmentedControl
              fullWidth
              value={setsToWin}
              onChange={setSetsToWin}
              data={[
                { label: '2', value: '2' },
                { label: '3', value: '3' },
                { label: '4', value: '4' },
              ]}
            />
          </Stack>

          {system !== 'knockout' && (
            <NumberInput
              label="Liczba grup"
              description="Zawodnicy zostaną rozdzieleni na tyle grup, każdy gra z każdym w swojej grupie."
              min={1}
              max={16}
              value={groups}
              onChange={setGroups}
              allowDecimal={false}
            />
          )}

          {system === 'group_knockout' && (
            <NumberInput
              label="Awansuje z każdej grupy"
              description="Najlepsi z każdej grupy zagrają w drabince. Pierwszy z pierwszej grupy trafia na drugiego z ostatniej. Wyników grup nie da się zmienić po utworzeniu drabinki."
              min={1}
              max={16}
              value={advance}
              onChange={setAdvance}
              allowDecimal={false}
            />
          )}

          <Group justify="flex-end" mt="sm">
            <Button variant="subtle" color="gray" onClick={close}>
              Anuluj
            </Button>
            <Button type="submit" loading={createTournament.isPending}>
              Utwórz
            </Button>
          </Group>
        </Stack>
      </form>
    </Modal>
  )
}
