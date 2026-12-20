import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { checkAnswer, getExercise, type Exercise } from './api'
import { getSeen, markSeen } from './seen'

const tile = 'rounded-lg border px-3 py-2 disabled:opacity-60'
const button = 'rounded-lg bg-blue-700 px-4 py-2 text-white disabled:opacity-40'

const messages = {
  correct: 'Correct!',
  incorrect: 'Not quite.',
  changed_meaning: 'Good grammar, but the meaning changed.',
  needs_review: "We're not sure about this one.",
}

export default function WordArrangement() {
  const [round, setRound] = useState(0)
  const { data, isPending, isError } = useQuery({
    queryKey: ['exercise', round],
    queryFn: () => getExercise(getSeen()),
    staleTime: Infinity,
    gcTime: 0,
  })

  if (isPending) return <p>Loading...</p>
  if (isError) return <p>Could not load an exercise. Is the backend running?</p>

  return <Question key={round} exercise={data} onNext={() => setRound(round + 1)} />
}

function Question({ exercise, onNext }: { exercise: Exercise; onNext: () => void }) {
  const [selected, setSelected] = useState<number[]>([])
  const check = useMutation({
    mutationFn: (answer: string) => checkAnswer(exercise.id, answer),
    onSuccess: () => markSeen(exercise.id),
  })
  const locked = check.isPending || check.isSuccess

  return (
    <section className="mt-6 space-y-4">
      <p>Tap the words in order. Tap a chosen word to remove it.</p>

      <div className="flex min-h-16 flex-wrap gap-2 border-b-2 pb-3">
        {selected.map((index) => (
          <button
            key={index}
            className={tile}
            disabled={locked}
            onClick={() => setSelected(selected.filter((i) => i !== index))}
          >
            {exercise.words[index]}
          </button>
        ))}
      </div>

      <div className="flex flex-wrap gap-2">
        {exercise.words.map((word, index) =>
          selected.includes(index) ? null : (
            <button
              key={index}
              className={tile}
              disabled={locked}
              onClick={() => setSelected([...selected, index])}
            >
              {word}
            </button>
          ),
        )}
      </div>

      {check.isSuccess ? (
          <div role="status" className="space-y-2">
          <p className="font-bold">{messages[check.data.result]}</p>
          {check.data.mistake && <p>Your mistake: {check.data.mistake}</p>}
          {check.data.correct_answer && <p>Answer: {check.data.correct_answer}</p>}
          {check.data.tense && <p>Tense: {check.data.tense}</p>}
          {check.data.word_order && <p>Word order: {check.data.word_order}</p>}
          <p>Rule: {check.data.explanation}</p>
          <button className={button} onClick={onNext}>Next</button>
        </div>
      ) : (
        <button
          className={button}
          disabled={selected.length !== exercise.words.length || check.isPending}
          onClick={() => check.mutate(selected.map((i) => exercise.words[i]).join(' '))}
        >
          Check
        </button>
      )}

      {check.isError && <p role="alert">Could not check your answer. Try again.</p>}
    </section>
  )
}