// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import WordArrangement from './WordArrangement'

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

  render(
    <QueryClientProvider client={new QueryClient()}>
      <WordArrangement />
    </QueryClientProvider>,
  )

  for (const word of ['She', 'goes', 'home']) {
    fireEvent.click(await screen.findByRole('button', { name: word }))
  }
  fireEvent.click(screen.getByRole('button', { name: 'Check' }))

  expect(await screen.findByText('Correct!')).toBeDefined()
  expect(screen.getByText('Tense: Present simple')).toBeDefined()
  expect(fetchMock.mock.calls[1][1].body).toBe('{"answer":"She goes home"}')
  expect(localStorage.getItem('seenExercises')).toBe('[1]')
})