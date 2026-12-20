export const tileClass = 'rounded-lg border px-3 py-2 disabled:opacity-60'
export const buttonClass = 'rounded-lg bg-blue-700 px-4 py-2 text-white disabled:opacity-40'

export const levels = ['easy', 'medium', 'hard'] as const
export type Level = (typeof levels)[number]

