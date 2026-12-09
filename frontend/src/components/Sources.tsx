import { ArrowUpRight, BookOpen, FileText, X } from 'lucide-react'
import { useState } from 'react'
import type { Citation } from '../chat/api'
import { sourceLabels } from './AnswerCard'
import { Drawer } from './Drawer'

function sourceLink(value: string | null) {
  if (!value) return null
  try {
    const url = new URL(value)
    return url.protocol === 'https:' || url.protocol === 'http:' ? url.href : null
  } catch {
    return null
  }
}

type CitationDrawerProps = {
  citations: Citation[]
  selectedId: string
  onClose: () => void
}

export function CitationDrawer({ citations, selectedId, onClose }: CitationDrawerProps) {
  const [activeId, setActiveId] = useState(selectedId)
  const citation = citations.find(({ id }) => id === activeId) ?? citations[0]
  const url = sourceLink(citation.url)
  const review = citation.review_status?.replace(/[_-]+/g, ' ')

  return (
    <Drawer label="Answer sources" side="right" onClose={onClose}>
      <section className="flex min-h-full flex-col bg-paper px-5 py-6 sm:px-7">
        <div className="mb-6 flex items-center justify-between border-b border-line pb-4">
          <h2 className="text-lg font-bold tracking-[-0.03em] text-ink">Answer sources</h2>
          <button className="icon-button" onClick={onClose} aria-label="Close sources">
            <X size={20} aria-hidden="true" />
          </button>
        </div>
        {citations.length > 1 && (
          <div className="mb-5 flex flex-wrap gap-2" aria-label="Select a source">
            {citations.map(({ id, title }) => (
              <button
                key={id}
                title={title}
                aria-label={`Show source ${id}`}
                aria-pressed={id === citation.id}
                className={`rounded-lg border px-3 py-1.5 text-sm font-semibold transition ${id === citation.id
                  ? 'border-sage bg-sage text-pine-strong'
                  : 'border-line text-muted hover:bg-leaf'}`}
                onClick={() => setActiveId(id)}
              >
                {id}
              </button>
            ))}
          </div>
        )}
        <div className="mb-2 flex flex-wrap gap-2 text-xs font-semibold text-pine">
          <span className="rounded-md bg-sage px-2 py-1">{citation.id}</span>
          <span className="rounded-md bg-sage px-2 py-1">{sourceLabels[citation.source]}</span>
        </div>
        <h3 className="text-2xl font-semibold leading-[1.2] tracking-[-0.04em] text-ink">{citation.title}</h3>
        {(review || citation.label_id) && (
          <dl className="mt-4 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm leading-6 text-muted">
            {review && <><dt className="font-semibold text-ink">Review status</dt><dd className="first-letter:uppercase">{review}</dd></>}
            {citation.label_id && <><dt className="font-semibold text-ink">DSLD label ID</dt><dd>{citation.label_id}</dd></>}
          </dl>
        )}
        {citation.excerpt && (
          <blockquote className="mt-5 border-l-2 border-pine/50 bg-leaf py-3 pr-3 pl-4 text-sm leading-6 whitespace-pre-wrap text-ink">
            {citation.excerpt}
          </blockquote>
        )}
        {url && (
          <a className="source-button mt-5 self-start" href={url} target="_blank" rel="noopener noreferrer">
            Open original source <ArrowUpRight size={15} aria-hidden="true" />
          </a>
        )}
      </section>
    </Drawer>
  )
}

const sourceGuide = [
  {
    name: 'NIH Dietary Supplement Label Database',
    icon: FileText,
    description: 'Find ingredient names, declared amounts, serving details, and warnings as they appear on a product label.',
    action: 'Browse DSLD',
    url: 'https://dsld.od.nih.gov/',
  },
  {
    name: 'NatMed clinical references',
    icon: BookOpen,
    description: 'See research summaries and supporting excerpts for specific ingredients or preparations. SupplementRx shows the review status with each citation.',
    action: 'Visit NatMed',
    url: 'https://naturalmedicines.therapeuticresearch.com/',
  },
]

export function EvidenceSources() {
  return (
    <section className="mx-auto w-full max-w-[740px] px-5 py-10 sm:px-8 sm:py-16">
      <h1 className="text-4xl font-semibold leading-tight tracking-[-0.06em] text-ink sm:text-5xl">Evidence sources</h1>
      <p className="mt-3 max-w-lg text-[15px] leading-6 text-muted">SupplementRx can cite product labels and clinical reference material. Each source has a different role in the answer.</p>
      <div className="mt-8 space-y-4">
        {sourceGuide.map(({ name, icon: Icon, description, action, url }) => (
          <article key={name} className="rounded-[20px] border border-line bg-paper p-5 sm:p-6">
            <Icon size={21} strokeWidth={1.75} className="mb-3 text-pine" aria-hidden="true" />
            <h2 className="text-lg font-semibold tracking-[-0.025em] text-ink">{name}</h2>
            <p className="mt-2 text-sm leading-6 text-muted">{description}</p>
            <a className="source-button mt-4 w-fit" href={url} target="_blank" rel="noopener noreferrer">
              {action} <ArrowUpRight size={14} aria-hidden="true" />
            </a>
          </article>
        ))}
      </div>
    </section>
  )
}
