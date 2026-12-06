// Adres backendu: z pliku .env (VITE_API_URL) albo domyślny, lokalny.
const API_URL: string = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

// Błąd zwrócony przez API (np. 404, 409) razem z komunikatem po polsku od backendu.
export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

// Wyciąga czytelny komunikat z odpowiedzi błędu FastAPI ({"detail": "..."} lub lista błędów).
function messageFrom(body: unknown, fallback: string): string {
  if (body && typeof body === 'object' && 'detail' in body) {
    const detail = (body as { detail: unknown }).detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      return detail
        .map((item) => (item && typeof item === 'object' && 'msg' in item ? String(item.msg) : ''))
        .filter(Boolean)
        .join('; ') || fallback
    }
  }
  return fallback
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_URL}${path}`, {
      ...init,
      headers: { 'Content-Type': 'application/json', ...init?.headers },
    })
  } catch {
    // brak odpowiedzi: serwer wyłączony, zły adres albo zablokowany przez CORS
    throw new ApiError(0, 'Nie można połączyć się z serwerem. Czy backend jest uruchomiony?')
  }

  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null)
    throw new ApiError(response.status, messageFrom(body, `Błąd serwera (${response.status})`))
  }
  // 204 No Content (np. po usunięciu) nie ma treści
  return (response.status === 204 ? undefined : await response.json()) as T
}
