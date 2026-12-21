import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { checkAnswer, friendlyError } from './api'
import { buttonClass, tileClass } from './constants'
import ExerciseSession from './ExerciseSession'
import { markSeen } from './seen'
import { Feedback, type QuestionProps } from './ui'

export default function FillBlank() {
  return (
    <ExerciseSession activity="fill-blank">
      {(exercise, onNext) => <BlankQuestion exercise={exercise} onNext={onNext} />}
    </ExerciseSession>
  )
}

export function BlankQuestion({
  exercise,
  onNext,
  onResult,
  nextLabel,
  remember = true,
}: QuestionProps) {
  const [typed, setTyped] = useState('')
  const [chosen, setChosen] = useState<string>()
  const check = useMutation({
    mutationFn: (answer: string) => checkAnswer(exercise.id, answer),
    onSuccess: (data, submitted) => {
      if (remember) markSeen(exercise.id)
      onResult?.(data, submitted)
    },
  })

  const options = exercise.options
  const answer = options ? chosen : typed.trim()
  const locked = check.isPending || check.isSuccess
  const [before, after] = (exercise.prompt ?? '').split('___')

  return (
    <section className="mt-6 space-y-4">
      <form
        className="space-y-4"
        onSubmit={(event) => {
          event.preventDefault()
          if (answer && !locked) check.mutate(answer)
        }}
      >
        <p className="text-lg">
          {before}
          <span className="mx-1 inline-block min-w-16 border-b-2 text-center font-bold">
            {answer}
          </span>
          {after}
        </p>

        {options ? (
          <div className="flex flex-wrap gap-2">
            {options.map((option) => (
              <button
                type="button"
                key={option}
                aria-pressed={chosen === option}
                disabled={locked}
                className={`${tileClass} ${chosen === option ? 'border-blue-700 bg-blue-50' : ''}`}
                onClick={() => setChosen(option)}
              >
                {option}
              </button>
            ))}
          </div>
        ) : (
          <input
            aria-label="Missing word"
            className="w-full rounded-lg border px-3 py-2 disabled:opacity-60"
            value={typed}
            disabled={locked}
            maxLength={40}
            autoComplete="off"
            autoFocus
            onChange={(event) => setTyped(event.target.value)}
          />
        )}

        {!check.isSuccess && (
          <button type="submit" className={buttonClass} disabled={!answer || check.isPending}>
            Check
          </button>
        )}
      </form>

      {check.isSuccess && (
        <Feedback
          exerciseId={exercise.id}
          result={check.data}
          onNext={onNext}
          nextLabel={nextLabel}
        />
      )}
        {check.isError && (
        <p role="alert">
          {friendlyError(check.error, 'Could not check your answer. Try again.')}
        </p>
      )}
    </section>
  )
}