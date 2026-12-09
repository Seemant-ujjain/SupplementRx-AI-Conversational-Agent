import { useEffect, useRef, useState } from 'react'
import { requestAnswer } from './api'
import type { Answer, Message } from './api'

export type Turn = { id: string; question: string } & (
  | { state: 'loading' }
  | { state: 'complete'; answer: Answer }
  | { state: 'error'; error: string }
)

export type Conversation = {
  id: string
  turns: Turn[]
}

const MAX_HISTORY_TURNS = 20
const MAX_ASSISTANT_LENGTH = 6000
const MAX_CONTEXT_LENGTH = 48_000

function messagesFor(turns: Turn[], question: string): Message[] {
  const completed = turns.filter((turn) => turn.state === 'complete').slice(-MAX_HISTORY_TURNS)
  const messages: Message[] = [{ role: 'user', content: question }]
  let length = question.length

  for (const turn of completed.reverse()) {
    const answer = turn.answer.content.slice(0, MAX_ASSISTANT_LENGTH).trim()
    length += turn.question.length + answer.length
    if (length > MAX_CONTEXT_LENGTH) break
    messages.unshift(
      { role: 'user', content: turn.question },
      { role: 'assistant', content: answer },
    )
  }
  return messages
}

export function useConversations() {
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  const requests = useRef(new Map<string, AbortController>())
  const active = conversations.find((conversation) => conversation.id === activeId)

  useEffect(() => {
    const inFlight = requests.current
    return () => {
      inFlight.forEach((controller) => controller.abort())
      inFlight.clear()
    }
  }, [])

  async function run(conversation: Conversation, turn: Turn) {
    if (requests.current.has(conversation.id)) return

    const controller = new AbortController()
    requests.current.set(conversation.id, controller)
    const pending: Turn = { id: turn.id, question: turn.question, state: 'loading' }
    const previousTurns = conversation.turns.filter((item) => item.id !== turn.id)
    const next = { ...conversation, turns: [...previousTurns, pending] }
    setConversations((items) => [next, ...items.filter((item) => item.id !== conversation.id)])

    function replaceTurn(result: Turn) {
      setConversations((items) => items.map((item) => item.id === conversation.id
        ? { ...item, turns: item.turns.map((entry) => entry.id === turn.id ? result : entry) }
        : item,
      ))
    }

    try {
      const answer = await requestAnswer(messagesFor(previousTurns, turn.question), controller.signal)
      if (!controller.signal.aborted) replaceTurn({ ...pending, state: 'complete', answer })
    } catch (error) {
      if (!controller.signal.aborted) {
        const message = error instanceof Error ? error.message : 'The chat service could not answer this question.'
        replaceTurn({ ...pending, state: 'error', error: message })
      }
    } finally {
      requests.current.delete(conversation.id)
    }
  }

  function send(question: string) {
    const trimmed = question.trim()
    if (!trimmed) return

    const conversation = active ?? { id: crypto.randomUUID(), turns: [] }
    setActiveId(conversation.id)
    void run(conversation, { id: crypto.randomUUID(), question: trimmed, state: 'loading' })
  }

  function retry(turn: Turn) {
    if (active && active.turns.at(-1)?.id === turn.id && turn.state === 'error') {
      void run(active, turn)
    }
  }

  return {
    conversations,
    active,
    activeId,
    setActiveId,
    send,
    retry,
    pending: active?.turns.some((turn) => turn.state === 'loading') ?? false,
  }
}
