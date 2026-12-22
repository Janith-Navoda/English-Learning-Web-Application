import { useState } from 'react'
import FillBlank from './FillBlank'
import Scenarios from './Scenarios'
import WordArrangement from './WordArrangement'

const tabs = [
  { id: 'word-arrangement', label: 'Word Arrangement' },
  { id: 'fill-blank', label: 'Fill in the Blanks' },
  { id: 'scenarios', label: 'Scenarios' },
] as const

export default function App() {
  const [activity, setActivity] = useState<(typeof tabs)[number]['id']>('word-arrangement')

  return (
    <main className="mx-auto max-w-xl px-4 pb-16 pt-8 sm:pt-12">
      <h1 className="text-2xl font-semibold tracking-tight">TenseLab</h1>

      <nav className="mt-6 flex gap-1 overflow-x-auto border-b border-line" aria-label="Activities">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            aria-current={tab.id === activity ? 'page' : undefined}
            className={`-mb-px shrink-0 whitespace-nowrap border-b-2 px-3 py-2 text-sm font-medium transition-colors ${
              tab.id === activity
                ? 'border-primary text-primary-text'
                : 'border-transparent text-muted hover:text-fg'
            }`}
            onClick={() => setActivity(tab.id)}
          >
            {tab.label}
          </button>
        ))}
      </nav>

      {activity === 'word-arrangement' ? (
        <WordArrangement />
      ) : activity === 'fill-blank' ? (
        <FillBlank />
      ) : (
        <Scenarios />
      )}
    </main>
  )
}