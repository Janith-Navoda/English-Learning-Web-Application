import { useState } from 'react'
import FillBlank from './FillBlank'
import WordArrangement from './WordArrangement'
import Scenarios from './Scenarios'

const tabs = [
  { id: 'word-arrangement', label: 'Word Arrangement' },
  { id: 'fill-blank', label: 'Fill in the Blanks' },
  { id: 'scenarios', label: 'Scenarios' },
] as const

export default function App() {
  const [activity, setActivity] = useState<(typeof tabs)[number]['id']>('word-arrangement')

  return (
    <main className="mx-auto max-w-xl p-6">
      <h1 className="text-2xl font-bold">English Learning</h1>

      <nav className="mt-4 flex flex-wrap gap-2 border-b pb-3" aria-label="Activities">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            aria-current={tab.id === activity ? 'page' : undefined}
            className={`rounded-lg px-3 py-1 ${
              tab.id === activity ? 'bg-blue-700 text-white' : 'border'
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