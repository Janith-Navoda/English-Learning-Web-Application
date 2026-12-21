// @vitest-environment jsdom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import Scenarios from './Scenarios'

afterEach(cleanup)

const checkResult = {
  result: 'correct',
  explanation: 'A rule.',
  tense: 'Present simple',
  word_order: null,
  mistake: null,
  correct_answer: null,
}

const conversation = {
  id: 1,
  title: 'Hotel',
  difficulty: 'easy',
  turns: [
    {
      position: 1,
      partner_line: 'Hello! How can I help?',
      exercise: {
        id: 10,
        type: 'word_arrangement',
        difficulty: 'easy',
        words: ['table', 'I', 'want', 'a'],
      },
    },
    {
      position: 2,
      partner_line: 'Anything else?',
      exercise: {
        id: 11,
        type: 'fill_blank',
        difficulty: 'easy',
        prompt: 'She ___ home.',
        options: ['go', 'goes'],
      },
    },
  ],
}

test('walks through a conversation and shows a summary', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn((input: RequestInfo | URL) => {
      const url = String(input)
      if (url === '/api/scenarios') {
        return Promise.resolve(
          Response.json([{ id: 1, slug: 'travel', title: 'Travel', description: 'Trips.' }]),
        )
      }
      if (url.includes('/conversation')) return Promise.resolve(Response.json(conversation))
      return Promise.resolve(Response.json(checkResult))
    }),
  )

  render(
    <QueryClientProvider client={new QueryClient()}>
      <Scenarios />
    </QueryClientProvider>,
  )

  fireEvent.click(await screen.findByRole('button', { name: /Travel/ }))
  expect(await screen.findByText('Hello! How can I help?')).toBeDefined()

  for (const word of ['I', 'want', 'a', 'table']) {
    fireEvent.click(await screen.findByRole('button', { name: word }))
  }
  fireEvent.click(screen.getByRole('button', { name: 'Check' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Next' }))

  expect(await screen.findByText('Anything else?')).toBeDefined()
  fireEvent.click(await screen.findByRole('button', { name: 'goes' }))
  fireEvent.click(screen.getByRole('button', { name: 'Check' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Finish' }))

  expect(await screen.findByText(/2 of 2 correct/)).toBeDefined()
  expect(localStorage.getItem('seenConversations')).toBe('[1]')
})

test('reports a conversation', async () => {
  const fetchMock = vi.fn((input: RequestInfo | URL) => {
    const url = String(input)
    if (url === '/api/scenarios') {
      return Promise.resolve(
        Response.json([{ id: 1, slug: 'travel', title: 'Travel', description: 'Trips.' }]),
      )
    }
    if (url.includes('/report')) return Promise.resolve(new Response(null, { status: 204 }))
    return Promise.resolve(Response.json(conversation))
  })
  vi.stubGlobal('fetch', fetchMock)

  render(
    <QueryClientProvider client={new QueryClient()}>
      <Scenarios />
    </QueryClientProvider>,
  )

  fireEvent.click(await screen.findByRole('button', { name: /Travel/ }))
  fireEvent.click(await screen.findByRole('button', { name: 'Report this conversation' }))

  expect(await screen.findByText("Thanks, we'll look into it.")).toBeDefined()
  expect(fetchMock).toHaveBeenCalledWith('/api/scenarios/conversations/1/report', {
    method: 'POST',
  })
})