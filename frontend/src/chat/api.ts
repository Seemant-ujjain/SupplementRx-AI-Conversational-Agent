export type Message = {
  role: 'user' | 'assistant'
  content: string
}

export type Citation = {
  id: string
  source: 'natmed' | 'dsld' | 'poison_control' | 'nih_ods'
  title: string
  url: string | null
  excerpt: string | null
  kg_node_id: string | null
  review_status: string | null
  label_id: string | null
}

export type Answer = {
  content: string
  status: 'answered' | 'needs_clarification' | 'insufficient_evidence' | 'safety_intercept'
  safety: { level: 'general' | 'caution' | 'urgent'; message: string | null }
  citations: Citation[]
}

type ChatResponse = {
  choices?: Array<{ message?: { content?: unknown } }>
  supplementrx?: Omit<Answer, 'content'>
  error?: { message?: unknown }
  detail?: unknown
}

export const MAX_QUESTION_LENGTH = 2000

export async function requestAnswer(messages: Message[], signal: AbortSignal): Promise<Answer> {
  const timeout = AbortSignal.timeout(100_000)
  let response: Response

  try {
    response = await fetch('/v1/chat/completions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model: 'supplementrx', messages, stream: false }),
      signal: AbortSignal.any([signal, timeout]),
    })
  } catch (error) {
    if (signal.aborted) throw error
    if (timeout.aborted) throw new Error('This request took too long. Try sending it again.')
    throw new Error('The chat service is unreachable. Check that the backend is running, then try again.')
  }

  const body: ChatResponse | null = await response.json().catch(() => null)

  if (!response.ok) {
    const detail = body?.error?.message ?? body?.detail
    if (typeof detail === 'string' && detail.trim().length && detail.length <= 280) {
      throw new Error(detail)
    }
    throw new Error(
      response.status === 422
        ? 'The chat service could not read this request. Try starting a new chat.'
        : 'The chat service is temporarily unavailable. Try again in a moment.',
    )
  }

  const answer = body?.choices?.[0]?.message?.content
  const metadata = body?.supplementrx
  if (typeof answer !== 'string' || !answer.trim() || !metadata?.safety || !Array.isArray(metadata.citations)) {
    throw new Error('The chat service returned an incomplete response. Try again.')
  }

  return { content: answer, ...metadata }
}
