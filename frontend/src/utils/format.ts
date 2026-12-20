import type { Player, Stage, TournamentStatus } from '../types/api.ts'

export const STATUS: Record<TournamentStatus, { label: string; color: string }> = {
  draft: { label: 'W przygotowaniu', color: 'gray' },
  in_progress: { label: 'W toku', color: 'lime' },
  finished: { label: 'Zakończony', color: 'red' },
}

// Krótki opis etapu, np. "Pucharowy, mecz do 3 wygranych setów".
export function describeStage(stage: Stage): string {
  const sets = stage.sets_to_win ? `mecz do ${stage.sets_to_win} wygranych setów` : ''
  if (stage.type === 'knockout') return `Pucharowy, ${sets}`
  if (stage.type === 'round_robin') {
    const groups = stage.config.groups ?? 1
    const advance = stage.config.advance ? `, z grupy awansuje ${stage.config.advance}` : ''
    return `Grupowy, ${groups} ${groups === 1 ? 'grupa' : groups < 5 ? 'grupy' : 'grup'}${advance}, ${sets}`
  }
  return 'Szwajcarski'
}

// Kolejność rankingu: od najwyższego Elo; przy remisie alfabetycznie po nazwisku (stała kolejność).
export const byEloDesc = (a: Player, b: Player) =>
  b.elo - a.elo || a.last_name.localeCompare(b.last_name, 'pl')

// Kurs z polskim przecinkiem, np. 1,45.
export const formatOdds = (value: number) => value.toFixed(2).replace('.', ',')

// Szansa na wygraną w procentach, np. 66%.
export const formatChance = (probability: number) => `${Math.round(probability * 100)}%`
