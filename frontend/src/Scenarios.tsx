import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import {
  ApiError,
  friendlyError,
  getConversation,
  getScenarios,
  reportConversation,
  type CheckResult,
  type Conversation,
  type Exercise,
  type Scenario,
} from './api'
import { buttonClass, type Level } from './constants'
import { BlankQuestion } from './FillBlank'
import { getSeenConversations, markConversationSeen } from './seen'
import { DifficultySelector, Loading } from './ui'
import { ArrangementQuestion } from './WordArrangement'



export default function Scenarios() {
  const [active, setActive] = useState<Scenario>()
  const [difficulty, setDifficulty] = useState<Level>('easy')
  const { data, isPending, isError, refetch } = useQuery({
    queryKey: ['scenarios'],
    queryFn: getScenarios,
    retry: 1,
  })

  if (active) {
    return (
      <ConversationSession
        scenario={active}
        difficulty={difficulty}
        onExit={() => setActive(undefined)}
      />
    )
  }

  return (
    <>
      <DifficultySelector value={difficulty} onChange={setDifficulty} />

      {isPending ? (
        <Loading text="Loading scenarios..." />
      ) : isError ? (
        <div role="alert" className="mt-6 space-y-2">
          <p>Could not load scenarios. Is the backend running?</p>
          <button className={buttonClass} onClick={() => refetch()}>Try again</button>
        </div>
      ) : (
        <ul className="mt-6 space-y-3">
          {data.map((scenario) => (
            <li key={scenario.id}>
              <button
                className="w-full rounded-lg border p-4 text-left"
                onClick={() => setActive(scenario)}
              >
                <span className="block font-bold">{scenario.title}</span>
                <span className="block text-sm">{scenario.description}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </>
  )
}

type SessionProps = { scenario: Scenario; difficulty: Level; onExit: () => void }

function ConversationSession({ scenario, difficulty, onExit }: SessionProps) {
  const [round, setRound] = useState(0)
  const { data, error, isPending, isError, refetch } = useQuery({
    queryKey: ['conversation', scenario.slug, difficulty, round],
    queryFn: () => getConversation(scenario.slug, getSeenConversations(), difficulty),
    staleTime: Infinity,
    gcTime: 0,
    retry: (count, error) =>
      !(error instanceof ApiError && error.status === 404) && count < 1,
  })

  return (
    <section className="mt-6 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold">{scenario.title}</h2>
        <button className="text-sm underline" onClick={onExit}>
          Back to scenarios
        </button>
      </div>
      

      {isPending ? (
        <Loading text="Loading conversation..." />
      ) : isError ? (
        error instanceof ApiError && error.status === 404 ? (
          <p role="status">No conversations at this level yet. Try another level.</p>
        ) : (
          <div role="alert" className="space-y-2">
            <p>{friendlyError(error, 'Could not load a conversation. Is the backend running?')}</p>
            <button className={buttonClass} onClick={() => refetch()}>Try again</button>
          </div>
        )
      ) : (
        <Chat
          key={round}
          conversation={data}
          onAgain={() => setRound(round + 1)}
          onExit={onExit}
        />
      )}
    </section>
  )
}

type Done = { line: string; reply: string; correct: boolean }

function replyText(exercise: Exercise, result: CheckResult, answer: string): string {
  const text = result.correct_answer ?? answer
  return exercise.prompt ? exercise.prompt.replace('___', text) : text
}

type ChatProps = { conversation: Conversation; onAgain: () => void; onExit: () => void }

function Chat({ conversation, onAgain, onExit }: ChatProps) {
  const [index, setIndex] = useState(0)
  const [done, setDone] = useState<Done[]>([])
  const [latest, setLatest] = useState<{ reply: string; correct: boolean }>()
  const { turns } = conversation
  const turn = turns[index]
  const finished = index >= turns.length
  const report = useMutation({ mutationFn: () => reportConversation(conversation.id) })

  function advance() {
    if (turn && latest) setDone([...done, { line: turn.partner_line, ...latest }])
    setLatest(undefined)
    setIndex(index + 1)
    if (index + 1 >= turns.length) markConversationSeen(conversation.id)
  }

  const questionProps = {
    remember: false,
    nextLabel: index === turns.length - 1 ? 'Finish' : 'Next',
    onNext: advance,
    onResult: (result: CheckResult, answer: string) =>
      setLatest({
        reply: replyText(turn.exercise, result, answer),
        correct: result.result === 'correct',
      }),
  }

  return (
    <div className="space-y-3">
        <div className="flex items-center justify-between gap-2">
        <p className="text-sm">{conversation.title}</p>
        {report.isSuccess ? (
          <p className="text-sm">Thanks, we'll look into it.</p>
        ) : (
          <button
            className="text-sm underline"
            disabled={report.isPending}
            onClick={() => report.mutate()}
          >
            Report this conversation
          </button>
        )}
      </div>
      {report.isError && (
        <p role="alert" className="text-sm">Could not send the report. Try again.</p>
      )}

      {done.map((item, position) => (
        <div key={position} className="space-y-2">
          <Bubble side="partner">{item.line}</Bubble>
          <Bubble side="learner" correct={item.correct}>{item.reply}</Bubble>
        </div>
      ))}

      {finished ? (
        <div role="status" className="space-y-3">
          <p className="font-bold">
            Conversation complete: {done.filter((item) => item.correct).length} of{' '}
            {turns.length} correct.
          </p>
          <div className="flex flex-wrap gap-2">
            <button className={buttonClass} onClick={onAgain}>Another conversation</button>
            <button className="rounded-lg border px-4 py-2" onClick={onExit}>
              Back to scenarios
            </button>
          </div>
        </div>
      ) : (
        <>
          <p className="text-sm">Turn {index + 1} of {turns.length}</p>
          <Bubble side="partner">{turn.partner_line}</Bubble>
          {turn.exercise.type === 'fill_blank' ? (
            <BlankQuestion key={index} exercise={turn.exercise} {...questionProps} />
          ) : (
            <ArrangementQuestion key={index} exercise={turn.exercise} {...questionProps} />
          )}
        </>
      )}
    </div>
  )
}

type BubbleProps = { side: 'partner' | 'learner'; correct?: boolean; children: string }

function Bubble({ side, correct, children }: BubbleProps) {
  const style =
    side === 'partner'
      ? 'bg-gray-100'
      : correct
        ? 'ml-auto bg-blue-700 text-white'
        : 'ml-auto border border-red-300 bg-red-50 text-red-900'
  const label =
    side === 'partner' ? 'Them: ' : correct ? 'You (correct): ' : 'You (incorrect): '

  return (
    <p className={`w-fit max-w-[85%] rounded-2xl px-3 py-2 ${style}`}>
      <span className="sr-only">{label}</span>
      {children}
    </p>
  )
}