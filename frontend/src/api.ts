export type Exercise = { id: number; difficulty: string; words: string[] }

export type CheckResult = {
  result: 'correct' | 'incorrect' | 'changed_meaning' | 'needs_review'
  explanation: string
  correct_answer: string | null
  tense: string | null
  word_order: string | null
  mistake: string | null
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`/api${url}`, options)
  if (!response.ok) throw new Error('Request failed')
  return response.json()
}

export function getExercise(seen: number[], difficulty: string) {
  const params = new URLSearchParams({ difficulty })
  seen.forEach((id) => params.append('seen', String(id)))
  return request<Exercise>(`/exercises/word-arrangement/random?${params}`)
}

export function checkAnswer(id: number, answer: string) {
  return request<CheckResult>(`/exercises/${id}/check`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ answer }),
  })
}

export async function reportExercise(id: number): Promise<void> {
  const response = await fetch(`/api/exercises/${id}/report`, { method: 'POST' })
  if (!response.ok) throw new Error('Request failed')
}

