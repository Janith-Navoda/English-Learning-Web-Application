import { useEffect, useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { reportExercise, type CheckResult, type Exercise } from './api'
import { buttonClass, levels, linkButtonClass, type Level } from './constants'

const messages = {
  correct: 'Correct!',
  incorrect: 'Not quite.',
  changed_meaning: 'Good grammar, but the meaning changed.',
  needs_review: "We're not sure about this one.",
}

const tones = {
  correct: { box: 'border-success bg-success-soft', title: 'text-success' },
  incorrect: { box: 'border-danger bg-danger-soft', title: 'text-danger' },
  changed_meaning: { box: 'border-warn bg-warn-soft', title: 'text-warn' },
  needs_review: { box: 'border-warn bg-warn-soft', title: 'text-warn' },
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
  const tone = tones[result.result]

  return (
    <div
      role="status"
      className={`mt-5 space-y-2 rounded-lg border-l-4 p-4 text-sm ${tone.box}`}
    >
      <p className={`text-base font-semibold ${tone.title}`}>{messages[result.result]}</p>
      {result.mistake && <p>Your mistake: {result.mistake}</p>}
      {result.correct_answer && <p>Answer: {result.correct_answer}</p>}
      {result.tense && <p className="text-muted">Grammar: {result.tense}</p>}
      {result.word_order && <p className="text-muted">Word order: {result.word_order}</p>}
      <p>Rule: {result.explanation}</p>
      <div className="flex flex-wrap items-center gap-4 pt-2">
        <button type="button" className={buttonClass} onClick={onNext}>
          {nextLabel}
        </button>
        {report.isSuccess ? (
          <p className="text-muted">Thanks, we'll look into it.</p>
        ) : (
          <button
            type="button"
            className={linkButtonClass}
            disabled={report.isPending}
            onClick={() => report.mutate()}
          >
            Report a problem
          </button>
        )}
      </div>
    </div>
  )
}

type SelectorProps = { value: Level; onChange: (level: Level) => void }

export function DifficultySelector({ value, onChange }: SelectorProps) {
  return (
    <div
      className="mt-6 inline-flex rounded-lg border border-line bg-surface p-1"
      role="group"
      aria-label="Difficulty"
    >
      {levels.map((level) => (
        <button
          key={level}
          aria-pressed={level === value}
          className={`rounded-md px-3 py-1 text-sm font-medium capitalize transition-colors ${
            level === value ? 'bg-primary text-on-primary' : 'text-muted hover:text-fg'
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
    <div role="status" className="mt-8 space-y-1 text-muted">
      <p>{text}</p>
      {slow && (
        <p className="text-sm">
          The server may be waking up. This can take up to a minute.
        </p>
      )}
    </div>
  )
}