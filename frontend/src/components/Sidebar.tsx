import { BookOpen, Clock3, MessageCircle, MessagesSquare, PanelLeftClose, Plus } from 'lucide-react'
import type { Conversation } from '../chat/useConversations'
import { BrandMark } from './Brand'

export type WorkspaceView = 'guide' | 'sources'

export type SidebarProps = {
  view: WorkspaceView
  conversations: Conversation[]
  activeId: string | null
  onNew: () => void
  onNavigate: (view: WorkspaceView) => void
  onSelect: (id: string) => void
  onClose?: () => void
}

export function Sidebar({ view, conversations, activeId, onNew, onNavigate, onSelect, onClose }: SidebarProps) {
  const links = [
    { view: 'guide' as const, label: 'Supplement guide', icon: MessagesSquare },
    { view: 'sources' as const, label: 'Evidence sources', icon: BookOpen },
  ]

  return (
    <div className="flex h-full flex-col px-4 pt-6 pb-4">
      <div className="mb-8 flex min-h-11 items-center gap-3 px-2">
        <BrandMark className="h-10 w-10 text-[19px]" />
        <div className="min-w-0">
          <div className="text-[16px] font-bold tracking-[-0.04em] text-ink">SupplementRx</div>
          <div className="text-[11px] font-medium text-muted">Evidence guide</div>
        </div>
        {onClose && (
          <button className="icon-button ml-auto" aria-label="Close navigation" onClick={onClose}>
            <PanelLeftClose size={19} aria-hidden="true" />
          </button>
        )}
      </div>

      <button
        className="mb-7 flex w-full items-center justify-center gap-2.5 rounded-xl bg-pine px-3.5 py-3 text-sm font-semibold text-white transition hover:bg-pine-strong"
        onClick={onNew}
      >
        <Plus size={18} aria-hidden="true" />
        New conversation
      </button>

      <nav aria-label="Workspace" className="flex flex-col gap-1">
        {links.map(({ view: page, label, icon: Icon }) => (
          <button
            key={page}
            onClick={() => onNavigate(page)}
            aria-current={view === page ? 'page' : undefined}
            className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-left text-[14px] font-medium transition ${view === page
              ? 'bg-sage text-pine-strong'
              : 'text-muted hover:bg-sidebar-hover hover:text-ink'}`}
          >
            <Icon size={17} strokeWidth={1.8} aria-hidden="true" />
            {label}
          </button>
        ))}
      </nav>

      {conversations.length > 0 && (
        <nav aria-label="Recent conversations" className="mt-8 min-h-0 flex-1 overflow-y-auto">
          <h2 className="mb-2 px-3 text-[11px] font-bold tracking-[0.12em] text-muted uppercase">Recent</h2>
          <div className="space-y-1">
            {conversations.map((conversation) => {
              const question = conversation.turns[0].question
              const selected = view === 'guide' && conversation.id === activeId
              return (
                <button
                  key={conversation.id}
                  className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-[13px] transition ${selected
                    ? 'bg-sage text-pine-strong'
                    : 'text-muted hover:bg-sidebar-hover hover:text-ink'}`}
                  aria-current={selected ? 'true' : undefined}
                  title={question}
                  onClick={() => onSelect(conversation.id)}
                >
                  <MessageCircle size={15} className="shrink-0" aria-hidden="true" />
                  <span className="truncate">{question}</span>
                </button>
              )
            })}
          </div>
        </nav>
      )}

      <footer className="mt-auto pt-6">
        <div className="flex items-center gap-2.5 border-t border-line px-2 pt-4 text-xs text-muted">
          <Clock3 size={15} strokeWidth={1.8} aria-hidden="true" />
          History stays in this tab
        </div>
      </footer>
    </div>
  )
}
