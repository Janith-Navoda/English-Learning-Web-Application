import { useMutation } from '@tanstack/react-query'
import { reportExercise, type CheckResult } from './api'
import { buttonClass } from './constants'

const messages = {
  correct: 'Correct!',
  incorrect: 'Not quite.',
  changed_meaning: 'Good grammar, but the meaning changed.',
  needs_review: "We're not sure about this one.",
}

type FeedbackProps = { exerciseId: number; result: CheckResult; onNext: () => void }

export function Feedback({ exerciseId, result, onNext }: FeedbackProps) {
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
          Next
        </button>
      </div>
    </div>
  )
}