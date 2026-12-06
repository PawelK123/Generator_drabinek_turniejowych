import { Tooltip } from '@mantine/core'
import { useHealth } from '../hooks/useHealth.ts'

// Kropka pokazująca, czy backend odpowiada (na telefonie bez podpisu).
export function ConnectionStatus() {
  const { data, isPending } = useHealth()
  const state = isPending ? 'checking' : data ? 'ok' : 'error'
  const label = {
    checking: 'Łączenie…',
    ok: 'Połączono z serwerem',
    error: 'Brak połączenia z serwerem',
  }[state]

  return (
    <Tooltip label={label}>
      <span className="status" role="status" aria-label={label}>
        <span className={`status-dot status-${state}`} />
        <span className="status-text">{state === 'ok' ? 'Serwer' : label}</span>
      </span>
    </Tooltip>
  )
}
