import { PanelLeft, Plus } from 'lucide-react'
import { useLayoutEffect, useRef, useState } from 'react'
import type { Citation } from './chat/api'
import { useConversations } from './chat/useConversations'
import { AnswerCard } from './components/AnswerCard'
import { Composer } from './components/Composer'
import { Drawer } from './components/Drawer'
import { Sidebar } from './components/Sidebar'
import type { WorkspaceView } from './components/Sidebar'
import { CitationDrawer, EvidenceSources } from './components/Sources'
import { Welcome } from './components/Welcome'

export function App() {
  const chat = useConversations()
  const [view, setView] = useState<WorkspaceView>('guide')
  const [draft, setDraft] = useState('')
  const [menuOpen, setMenuOpen] = useState(false)
  const [sources, setSources] = useState<{ citations: Citation[]; selectedId: string } | null>(null)
  const viewport = useRef<HTMLDivElement>(null)
  const followBottom = useRef(true)
  const turns = chat.active?.turns ?? []
  const lastTurn = turns.at(-1)

  useLayoutEffect(() => {
    const element = viewport.current
    if (!element) return
    if (view !== 'guide' || !lastTurn) {
      element.scrollTop = 0
    } else if (followBottom.current) {
      element.scrollTop = element.scrollHeight
    }
  }, [chat.activeId, lastTurn?.id, lastTurn?.state, view])

  function send(question: string) {
    if (chat.pending || !question.trim()) return
    setDraft('')
    followBottom.current = true
    chat.send(question)
  }

  function navigate(next: WorkspaceView) {
    followBottom.current = true
    setView(next)
    setMenuOpen(false)
  }

  function select(id: string | null) {
    chat.setActiveId(id)
    setDraft('')
    navigate('guide')
  }

  const sidebarProps = {
    view,
    conversations: chat.conversations,
    activeId: chat.activeId,
    onNavigate: navigate,
    onNew: () => select(null),
    onSelect: select,
  }

  return (
    <div className="app-shell">
      <aside className="hidden min-h-0 border-r border-line bg-sidebar lg:block">
        <Sidebar {...sidebarProps} />
      </aside>

      {menuOpen && (
        <Drawer side="left" label="Workspace navigation" onClose={() => setMenuOpen(false)}>
          <div className="h-full bg-sidebar">
            <Sidebar {...sidebarProps} onClose={() => setMenuOpen(false)} />
          </div>
        </Drawer>
      )}

      <main className="flex min-h-0 min-w-0 flex-col">
        <header className="flex min-h-[65px] shrink-0 items-center gap-3 border-b border-line bg-canvas px-4 sm:px-7 lg:min-h-[68px]">
          <button className="icon-button lg:hidden" aria-label="Open navigation" onClick={() => setMenuOpen(true)}>
            <PanelLeft size={20} strokeWidth={1.75} aria-hidden="true" />
          </button>
          <div className="min-w-0 text-[15px] font-bold tracking-[-0.025em] text-ink">
            {view === 'guide' ? 'Supplement guide' : 'Workspace'}
          </div>
          <button className="icon-button ml-auto lg:hidden" aria-label="New conversation" onClick={() => select(null)}>
            <Plus size={21} strokeWidth={1.75} aria-hidden="true" />
          </button>
        </header>

        <div
          ref={viewport}
          className="min-h-0 flex-1 overflow-x-hidden overflow-y-auto overscroll-contain"
          onScroll={(event) => {
            if (view !== 'guide') return
            const element = event.currentTarget
            followBottom.current = element.scrollHeight - element.clientHeight - element.scrollTop < 110
          }}
        >
          {view === 'sources' && <EvidenceSources />}
          {view === 'guide' && turns.length === 0 && (
            <div className="grid min-h-full items-center">
              <Welcome onSend={send} />
            </div>
          )}
          {view === 'guide' && turns.length > 0 && (
            <section role="log" aria-label="Conversation" className="mx-auto flex w-full max-w-[804px] flex-col gap-6 px-4 pt-6 pb-5 sm:gap-7 sm:px-8 sm:pt-9">
              {turns.map((turn) => (
                <div key={turn.id} className="flex min-w-0 flex-col gap-3.5">
                  <article aria-label="Your message" className="max-w-[87%] self-end rounded-[19px] rounded-br-[5px] bg-pine px-4 py-3 text-[15px] leading-6 whitespace-pre-wrap text-white [overflow-wrap:anywhere] sm:px-5">
                    {turn.question}
                  </article>
                  <AnswerCard
                    turn={turn}
                    onCitations={(citations, selectedId) => setSources({ citations, selectedId })}
                    onRetry={turn.id === lastTurn?.id ? () => chat.retry(turn) : undefined}
                  />
                </div>
              ))}
            </section>
          )}
        </div>

        {view === 'guide' && (
          <Composer value={draft} onChange={setDraft} onSend={() => send(draft)} pending={chat.pending} />
        )}
      </main>

      {sources && <CitationDrawer {...sources} onClose={() => setSources(null)} />}
    </div>
  )
}
