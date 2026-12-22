export const levels = ['easy', 'medium', 'hard'] as const
export type Level = (typeof levels)[number]

export const tileClass =
  'rounded-lg border border-line bg-surface px-3.5 py-2 transition-colors enabled:hover:border-primary disabled:cursor-not-allowed disabled:opacity-60'

export const chosenTileClass =
  'rounded-lg border border-primary bg-primary-soft px-3.5 py-2 transition-colors disabled:cursor-not-allowed disabled:opacity-60'

export const buttonClass =
  'rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-on-primary transition-colors enabled:hover:bg-primary-hover disabled:cursor-not-allowed disabled:opacity-40'

export const secondaryButtonClass =
  'rounded-lg border border-line bg-surface px-5 py-2.5 text-sm font-medium transition-colors hover:border-primary'

export const linkButtonClass =
  'text-sm text-muted underline underline-offset-2 transition-colors hover:text-fg disabled:opacity-60'

export const cardClass = 'rounded-xl border border-line bg-surface p-5'