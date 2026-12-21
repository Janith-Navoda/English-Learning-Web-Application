function read(key: string): number[] {
  try {
    const value = JSON.parse(localStorage.getItem(key) ?? '[]')
    return Array.isArray(value) ? value.filter((id) => Number.isInteger(id)) : []
  } catch {
    return []
  }
}

function add(key: string, id: number, max: number): void {
  try {
    const seen = read(key).filter((item) => item !== id)
    localStorage.setItem(key, JSON.stringify([...seen, id].slice(-max)))
  } catch {
    // Storage unavailable: items may repeat, which is acceptable.
  }
}

export const getSeen = () => read('seenExercises')
export const markSeen = (id: number) => add('seenExercises', id, 300)
export const getSeenConversations = () => read('seenConversations')
export const markConversationSeen = (id: number) => add('seenConversations', id, 100)