import { Fragment, useState, type ReactNode } from 'react'
import { useQuery } from '@tanstack/react-query'
import { buttonClass, levels, type Level } from './constants'
import { getSeen } from './seen'
import { ApiError, getExercise, type Activity, type Exercise } from './api'

type Props = {
  activity: Activity
  children: (exercise: Exercise, onNext: () => void) => ReactNode
}

export default function ExerciseSession({ activity, children }: Props) {
  const [round, setRound] = useState(0)
  const [difficulty, setDifficulty] = useState<Level>('easy')
  const { data, error, isPending, isError, refetch } = useQuery({
    queryKey: ['exercise', activity, difficulty, round],
    queryFn: () => getExercise(activity, getSeen(), difficulty),
    staleTime: Infinity,
    gcTime: 0,
    retry: (count, error) =>
      !(error instanceof ApiError && error.status === 404) && count < 1,
  })

  return (
    <>
      <div className="mt-4 flex gap-2" role="group" aria-label="Difficulty">
        {levels.map((level) => (
          <button
            key={level}
            aria-pressed={level === difficulty}
            className={`rounded-lg border px-3 py-1 capitalize ${
              level === difficulty ? 'bg-blue-700 text-white' : ''
            }`}
            onClick={() => {
              setDifficulty(level)
              setRound(round + 1)
            }}
          >
            {level}
          </button>
        ))}
      </div>

      {isPending ? (
        <p role="status" className="mt-6">Loading question...</p>
      ) : isError ? (
        error instanceof ApiError && error.status === 404 ? (
          <p role="status" className="mt-6">
            No questions at this level yet. Try another level.
          </p>
        ) : (
          <div role="alert" className="mt-6 space-y-2">
            <p>Could not load a question. Is the backend running?</p>
            <button className={buttonClass} onClick={() => refetch()}>Try again</button>
          </div>
        )
      ) : (
        <Fragment key={round}>{children(data, () => setRound(round + 1))}</Fragment>
      )}
    </>
  )
}