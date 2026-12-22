import { Fragment, useState, type ReactNode } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  ApiError,
  friendlyError,
  getExercise,
  type Activity,
  type Exercise,
} from './api'
import { buttonClass, type Level } from './constants'
import { getSeen } from './seen'
import { DifficultySelector, Loading } from './ui'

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
      <DifficultySelector
        value={difficulty}
        onChange={(level) => {
          setDifficulty(level)
          setRound(round + 1)
        }}
      />

      {isPending ? (
        <Loading text="Loading question..." />
      ) : isError ? (
        error instanceof ApiError && error.status === 404 ? (
          <p role="status" className="mt-8 text-muted">
            No questions at this level yet. Try another level.
          </p>
        ) : (
          <div
            role="alert"
            className="mt-6 space-y-3 rounded-xl border border-danger-line bg-danger-soft p-4 text-sm text-danger"
          >
            <p>{friendlyError(error, 'Could not load a question. Is the backend running?')}</p>
            <button className={buttonClass} onClick={() => refetch()}>Try again</button>
          </div>
        )
      ) : (
        <Fragment key={round}>{children(data, () => setRound(round + 1))}</Fragment>
      )}
    </>
  )
}