const KEY = 'seenExercises'
const MAX = 300

export function getSeen(): number[] {
  try {
    const value = JSON.parse(localStorage.getItem(KEY) ?? '[]')
    return Array.isArray(value) ? value.filter((id) => Number.isInteger(id)) : []
  } catch {
    return []
  }
}

export function markSeen(id: number): void {
  try {
    const seen = getSeen().filter((item) => item !== id)
    localStorage.setItem(KEY, JSON.stringify([...seen, id].slice(-MAX)))
  } catch {
    // Storage unavailable: questions may repeat, which is acceptable.
  }
}