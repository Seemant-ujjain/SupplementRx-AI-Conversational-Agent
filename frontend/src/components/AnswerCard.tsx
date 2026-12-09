import { AlertTriangle, ArrowUpRight, BookOpenCheck, CircleHelp, LoaderCircle, RotateCcw, ShieldAlert } from 'lucide-react'
import Markdown from 'react-markdown'
import type { Answer, Citation } from '../chat/api'
import type { Turn } from '../chat/useConversations'
import { BrandMark } from './Brand'

const statusLabels: Record<Answer['status'], string> = {
  answered: 'Evidence summary',
  needs_clarification: 'Follow-up needed',
  insufficient_evidence: 'Insufficient evidence',
  safety_intercept: 'Safety guidance',
}

export const sourceLabels: Record<Citation['source'], string> = {
  natmed: 'NatMed clinical reference',
  dsld: 'DSLD product label',
  poison_control: 'Poison Control',
  nih_ods: 'NIH Office of Dietary Supplements',
}

function Reply({ answer, onCitation }: { answer: Answer; onCitation: (id: string) => void }) {
  const ids = new Set(answer.citations.map((citation) => citation.id))
  const content = answer.content.replace(/\[(S\d+)\](?!\()/g, (match, id: string) =>
    ids.has(id) ? `[${id}](#citation-${id})` : match,
  )
  const urgent = answer.safety.level === 'urgent'
  const caution = answer.safety.level === 'caution' || answer.status === 'insufficient_evidence'
  const Icon = urgent ? ShieldAlert : caution ? AlertTriangle : answer.status === 'needs_clarification' ? CircleHelp : BookOpenCheck
  const tone = urgent ? 'notice-urgent' : caution ? 'notice-caution' : 'notice-general'
  const safetyNote = answer.safety.message?.trim()

  return (
    <div className="min-w-0 flex-1">
      <div className={`reply-status ${tone}`}>
        <Icon size={15} strokeWidth={1.8} aria-hidden="true" />
        {urgent
          ? 'Urgent safety guidance'
          : answer.status === 'answered' && caution ? 'Evidence summary · use caution' : statusLabels[answer.status]}
      </div>
      <div className="reply-copy mt-2.5 break-words">
        <Markdown components={{
          a: ({ href, children }) => {
            const id = href?.match(/^#citation-(S\d+)$/)?.[1]
            return id && ids.has(id)
              ? <button type="button" className="inline-citation" aria-label={`Open source ${id}`} onClick={() => onCitation(id)}>{children}</button>
              : <>{children}</>
          },
          img: ({ alt }) => <>{alt}</>,
          pre: ({ children }) => <pre className="overflow-x-auto">{children}</pre>,
        }}>
          {content}
        </Markdown>
      </div>
      {safetyNote && safetyNote !== answer.content.trim() && (
        <p className={`reply-note ${tone}`}>
          <Icon size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
          <span>{safetyNote}</span>
        </p>
      )}
      {answer.citations.length > 0 && (
        <div className="mt-4 flex flex-wrap gap-2" aria-label="Sources">
          {answer.citations.map((citation) => (
            <button
              key={citation.id}
              className="source-button"
              title={citation.title}
              onClick={() => onCitation(citation.id)}
            >
              <span className="rounded bg-sage px-1.5 py-0.5 font-bold text-pine">{citation.id}</span>
              <span className="min-w-0 truncate">{citation.title || sourceLabels[citation.source]}</span>
              <ArrowUpRight size={13} className="shrink-0" aria-hidden="true" />
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

type AnswerCardProps = {
  turn: Turn
  onCitations: (citations: Citation[], id: string) => void
  onRetry?: () => void
}

export function AnswerCard({ turn, onCitations, onRetry }: AnswerCardProps) {
  return (
    <article aria-label="SupplementRx answer" className="flex min-w-0 items-start gap-3 rounded-[20px] border border-line bg-paper px-4 py-4 sm:gap-4 sm:p-5">
      <BrandMark className="size-8 text-[15px] sm:size-9 sm:text-[16px]" />
      {turn.state === 'loading' && (
        <div className="flex min-h-8 items-center gap-2.5 text-sm font-medium text-muted" role="status">
          <LoaderCircle size={17} className="motion-safe:animate-spin text-pine" aria-hidden="true" />
          Checking sources…
        </div>
      )}
      {turn.state === 'error' && (
        <div className="flex min-w-0 flex-col items-start gap-2.5">
          <p className="text-sm leading-6 text-muted" role="alert">{turn.error}</p>
          {onRetry && (
            <button className="source-button" onClick={onRetry}>
              <RotateCcw size={15} aria-hidden="true" />
              Retry
            </button>
          )}
        </div>
      )}
      {turn.state === 'complete' && <Reply answer={turn.answer} onCitation={(id) => onCitations(turn.answer.citations, id)} />}
    </article>
  )
}
