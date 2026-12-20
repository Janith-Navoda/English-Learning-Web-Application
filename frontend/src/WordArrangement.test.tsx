// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import WordArrangement from './WordArrangement'

afterEach(cleanup)

function renderApp() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <WordArrangement />
    </QueryClientProvider>,
  )
}

test('arranges words and shows feedback', async () => {
  const fetchMock = vi
    .fn()
    .mockResolvedValueOnce(
      Response.json({ id: 1, difficulty: 'easy', words: ['home', 'She', 'goes'] }),
    )
    .mockResolvedValueOnce(
      Response.json({
        result: 'correct',
        explanation: 'Good.',
        tense: 'Present simple',
        word_order: 'Subject + verb',
        mistake: null,
        correct_answer: null,
      }),
    )
  vi.stubGlobal('fetch', fetchMock)

  renderApp()

  for (const word of ['She', 'goes', 'home']) {
    fireEvent.click(await screen.findByRole('button', { name: word }))
  }
  fireEvent.click(screen.getByRole('button', { name: 'Check' }))

  expect(await screen.findByText('Correct!')).toBeDefined()
  expect(screen.getByText('Grammar: Present simple')).toBeDefined()
  expect(fetchMock.mock.calls[1][1].body).toBe('{"answer":"She goes home"}')
  expect(localStorage.getItem('seenExercises')).toBe('[1]')
})

test('requests the chosen difficulty', async () => {
  const fetchMock = vi
    .fn()
    .mockImplementation(() =>
      Promise.resolve(Response.json({ id: 2, difficulty: 'hard', words: ['a', 'b'] })),
    )
  vi.stubGlobal('fetch', fetchMock)

  renderApp()
  fireEvent.click(screen.getByRole('button', { name: 'hard' }))

  await waitFor(() =>
    expect(
      fetchMock.mock.calls.some(([url]) => String(url).includes('difficulty=hard')),
    ).toBe(true),
  )
})