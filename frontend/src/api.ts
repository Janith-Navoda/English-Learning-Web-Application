const API_URL: string = import.meta.env.VITE_API_URL ?? '/api'
export type Activity = 'word-arrangement' | 'fill-blank'

export type Exercise = {
  id: number
  type: string
  difficulty: string
  words?: string[]
  prompt?: string
  options?: string[]
}

export type CheckResult = {
  result: 'correct' | 'incorrect' | 'changed_meaning' | 'needs_review'
  explanation: string
  tense: string | null
  word_order: string | null
  mistake: string | null
  correct_answer: string | null
}

export class ApiError extends Error {
  status: number

  constructor(status: number) {
    super(`Request failed (${status})`)
    this.status = status
  }
}

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${url}`, options)
  if (!response.ok) throw new ApiError(response.status)
  return response.json()
}

export function getExercise(activity: Activity, seen: number[], difficulty: string) {
  const params = new URLSearchParams({ difficulty })
  seen.forEach((id) => params.append('seen', String(id)))
  return request<Exercise>(`/exercises/${activity}/random?${params}`)
}

export function checkAnswer(id: number, answer: string) {
  return request<CheckResult>(`/exercises/${id}/check`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ answer }),
  })
}

export async function reportExercise(id: number): Promise<void> {
  const response = await fetch(`${API_URL}/exercises/${id}/report`, { method: 'POST' })
  if (!response.ok) throw new Error('Request failed')
}


export type Scenario = { id: number; slug: string; title: string; description: string }
export type Turn = { position: number; partner_line: string; exercise: Exercise }
export type Conversation = { id: number; title: string; difficulty: string; turns: Turn[] }

export function getScenarios() {
  return request<Scenario[]>('/scenarios')
}

export function getConversation(slug: string, seen: number[], difficulty: string) {
  const params = new URLSearchParams({ difficulty })
  seen.forEach((id) => params.append('seen', String(id)))
  return request<Conversation>(`/scenarios/${slug}/conversation?${params}`)
}

export async function reportConversation(id: number): Promise<void> {
  const response = await fetch(`${API_URL}/scenarios/conversations/${id}/report`, {
    method: 'POST',
  })
  if (!response.ok) throw new ApiError(response.status)
}

export function friendlyError(error: unknown, fallback: string): string {
  return error instanceof ApiError && error.status === 429
    ? "You're going a little fast. Wait a few seconds and try again."
    : fallback
}