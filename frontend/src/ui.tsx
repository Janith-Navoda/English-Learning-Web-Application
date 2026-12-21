import { useEffect, useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { reportExercise, type CheckResult, type Exercise } from './api'
import { buttonClass, levels, type Level } from './constants'

const messages = {
  correct: 'Correct!',
  incorrect: 'Not quite.',
  changed_meaning: 'Good grammar, but the meaning changed.',
  needs_review: "We're not sure about this one.",
}

export type QuestionProps = {
  exercise: Exercise
  onNext: () => void
  onResult?: (result: CheckResult, answer: string) => void
  nextLabel?: string
  remember?: boolean
}

type FeedbackProps = {
  exerciseId: number
  result: CheckResult
  onNext: () => void
  nextLabel?: string
}

export function Feedback({ exerciseId, result, onNext, nextLabel = 'Next' }: FeedbackProps) {
  const report = useMutation({ mutationFn: () => reportExercise(exerciseId) })

  return (
    <div role="status" className="mt-4 space-y-2">
      <p className="font-bold">{messages[result.result]}</p>
      {result.mistake && <p>Your mistake: {result.mistake}</p>}
      {result.correct_answer && <p>Answer: {result.correct_answer}</p>}
      {result.tense && <p>Grammar: {result.tense}</p>}
      {result.word_order && <p>Word order: {result.word_order}</p>}
      <p>Rule: {result.explanation}</p>
      {report.isSuccess ? (
        <p>Thanks, we'll look into it.</p>
      ) : (
        <button
          type="button"
          className="text-sm underline"
          disabled={report.isPending}
          onClick={() => report.mutate()}
        >
          Report a problem
        </button>
      )}
      <div>
        <button type="button" className={buttonClass} onClick={onNext}>
          {nextLabel}
        </button>
      </div>
    </div>
  )
}

type SelectorProps = { value: Level; onChange: (level: Level) => void }

export function DifficultySelector({ value, onChange }: SelectorProps) {
  return (
    <div className="mt-4 flex gap-2" role="group" aria-label="Difficulty">
      {levels.map((level) => (
        <button
          key={level}
          aria-pressed={level === value}
          className={`rounded-lg border px-3 py-1 capitalize ${
            level === value ? 'bg-blue-700 text-white' : ''
          }`}
          onClick={() => onChange(level)}
        >
          {level}
        </button>
      ))}
    </div>
  )
}

export function Loading({ text }: { text: string }) {
  const [slow, setSlow] = useState(false)

  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), 5000)
    return () => clearTimeout(timer)
  }, [])

  return (
    <div role="status" className="mt-6 space-y-1">
      <p>{text}</p>
      {slow && (
        <p className="text-sm">
          The server may be waking up. This can take up to a minute.
        </p>
      )}
    </div>
  )
}