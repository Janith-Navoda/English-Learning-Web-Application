import { useQuery } from '@tanstack/react-query'

async function fetchHealth(): Promise<{ status: string }> {
  const response = await fetch('/api/health')
  if (!response.ok) throw new Error('Backend unavailable')
  return response.json()
}

export default function App() {
  const { data, isPending, isError } = useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
  })

  return (
    <main className="mx-auto max-w-xl p-6">
      <h1 className="text-2xl font-bold">English Learning</h1>
      <p className="mt-4">
        Backend: {isPending ? 'checking...' : isError ? 'unavailable' : data.status}
      </p>
    </main>
  )
}