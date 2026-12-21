// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import FillBlank from './FillBlank'

afterEach(cleanup)

function renderApp() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <FillBlank />
    </QueryClientProvider>,
  )
}

function checkResult(overrides = {}) {
  return Response.json({
    result: 'correct',
    explanation: 'A rule.',
    tense: 'Present simple',
    word_order: null,
    mistake: null,
    correct_answer: null,
    ...overrides,
  })
}

test('chooses an option and shows feedback', async () => {
  const fetchMock = vi
    .fn()
    .mockResolvedValueOnce(
      Response.json({
        id: 3,
        type: 'fill_blank',
        difficulty: 'easy',
        prompt: 'She ___ to school.',
        options: ['go', 'goes'],
      }),
    )
    .mockResolvedValueOnce(checkResult())
  vi.stubGlobal('fetch', fetchMock)

  renderApp()
  fireEvent.click(await screen.findByRole('button', { name: 'goes' }))
  fireEvent.click(screen.getByRole('button', { name: 'Check' }))

  expect(await screen.findByText('Correct!')).toBeDefined()
  expect(fetchMock.mock.calls[1][1].body).toBe('{"answer":"goes"}')
})

test('types the missing word', async () => {
  const fetchMock = vi
    .fn()
    .mockResolvedValueOnce(
      Response.json({
        id: 4,
        type: 'fill_blank',
        difficulty: 'easy',
        prompt: 'Written ___ my father.',
      }),
    )
    .mockResolvedValueOnce(
      checkResult({ result: 'incorrect', mistake: 'Not that word.', correct_answer: 'by' }),
    )
  vi.stubGlobal('fetch', fetchMock)

  renderApp()
  fireEvent.change(await screen.findByLabelText('Missing word'), {
    target: { value: 'from' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Check' }))

  expect(await screen.findByText('Not quite.')).toBeDefined()
  expect(screen.getByText('Answer: by')).toBeDefined()
})



test('explains when a level has no questions', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('{}', { status: 404 })))

  renderApp()

  expect(await screen.findByText(/No questions at this level yet/)).toBeDefined()
})

test('asks the learner to slow down when rate limited', async () => {
  const fetchMock = vi
    .fn()
    .mockResolvedValueOnce(
      Response.json({
        id: 3,
        type: 'fill_blank',
        difficulty: 'easy',
        prompt: 'She ___ to school.',
        options: ['go', 'goes'],
      }),
    )
    .mockResolvedValueOnce(new Response('{}', { status: 429 }))
  vi.stubGlobal('fetch', fetchMock)

  renderApp()
  fireEvent.click(await screen.findByRole('button', { name: 'goes' }))
  fireEvent.click(screen.getByRole('button', { name: 'Check' }))

  expect(await screen.findByText(/going a little fast/)).toBeDefined()
})