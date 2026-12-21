import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { checkAnswer, friendlyError } from './api'
import { buttonClass, tileClass } from './constants'
import ExerciseSession from './ExerciseSession'
import { markSeen } from './seen'
import { Feedback, type QuestionProps } from './ui'

export default function WordArrangement() {
  return (
    <ExerciseSession activity="word-arrangement">
      {(exercise, onNext) => <ArrangementQuestion exercise={exercise} onNext={onNext} />}
    </ExerciseSession>
  )
}

export function ArrangementQuestion({
  exercise,
  onNext,
  onResult,
  nextLabel,
  remember = true,
}: QuestionProps) {
  const words = exercise.words ?? []
  const [selected, setSelected] = useState<number[]>([])
  const check = useMutation({
    mutationFn: (answer: string) => checkAnswer(exercise.id, answer),
    onSuccess: (data, answer) => {
      if (remember) markSeen(exercise.id)
      onResult?.(data, answer)
    },
  })
  const locked = check.isPending || check.isSuccess

  return (
    <section className="mt-6 space-y-4">
      <p>Tap the words in order. Tap a chosen word to remove it.</p>

      <div className="flex min-h-16 flex-wrap gap-2 border-b-2 pb-3">
        {selected.map((index) => (
          <button
            key={index}
            className={tileClass}
            disabled={locked}
            onClick={() => setSelected(selected.filter((i) => i !== index))}
          >
            {words[index]}
          </button>
        ))}
      </div>

      <div className="flex flex-wrap gap-2">
        {words.map((word, index) =>
          selected.includes(index) ? null : (
            <button
              key={index}
              className={tileClass}
              disabled={locked}
              onClick={() => setSelected([...selected, index])}
            >
              {word}
            </button>
          ),
        )}
      </div>

      {check.isSuccess ? (
        <Feedback
          exerciseId={exercise.id}
          result={check.data}
          onNext={onNext}
          nextLabel={nextLabel}
        />
      ) : (
        <button
          className={buttonClass}
          disabled={selected.length !== words.length || check.isPending}
          onClick={() => check.mutate(selected.map((i) => words[i]).join(' '))}
        >
          Check
        </button>
      )}

        {check.isError && (
        <p role="alert">
          {friendlyError(check.error, 'Could not check your answer. Try again.')}
        </p>
      )}
    </section>
  )
}