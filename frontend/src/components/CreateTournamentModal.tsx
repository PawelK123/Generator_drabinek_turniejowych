import { Button, Group, Modal, NumberInput, SegmentedControl, Stack, Text, TextInput } from '@mantine/core'
import { useMediaQuery } from '@mantine/hooks'
import { notifications } from '@mantine/notifications'
import { useState, type FormEvent } from 'react'
import { ApiError } from '../api/client.ts'
import { useCreateTournament } from '../hooks/useTournaments.ts'
import type { StageInput } from '../types/api.ts'

interface Props {
  opened: boolean
  onClose: () => void
}

// Okno tworzenia turnieju z jednym etapem: pucharowym albo grupowym (na telefonie na cały ekran).
export function CreateTournamentModal({ opened, onClose }: Props) {
  const isMobile = useMediaQuery('(max-width: 48em)')
  const createTournament = useCreateTournament()
  const [name, setName] = useState('')
  const [system, setSystem] = useState<StageInput['type']>('knockout')
  const [setsToWin, setSetsToWin] = useState('3')
  const [groups, setGroups] = useState<number | string>(1)
  const [nameError, setNameError] = useState<string>()

  function close() {
    setName('')
    setSystem('knockout')
    setSetsToWin('3')
    setGroups(1)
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

    const stage: StageInput = { type: system, sets_to_win: Number(setsToWin) }
    if (system === 'round_robin') stage.groups = Math.max(1, Number(groups) || 1)

    createTournament.mutate(
      { name: trimmed, stages: [stage] },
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
              onChange={(value) => setSystem(value as StageInput['type'])}
              data={[
                { label: 'Pucharowy', value: 'knockout' },
                { label: 'Grupowy', value: 'round_robin' },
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

          {system === 'round_robin' && (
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
