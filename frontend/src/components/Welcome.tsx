import { ArrowUpRight, BookOpenText, ScanLine, ShieldCheck } from 'lucide-react'
import { BrandMark } from './Brand'

const starters = [
  {
    label: 'Understand an ingredient',
    question: 'What does the evidence say about melatonin for jet lag?',
    icon: BookOpenText,
  },
  {
    label: 'Read a product label',
    question: 'What serving size is listed for Creatine ATP SX-7 (DSLD label 38826)?',
    icon: ScanLine,
  },
  {
    label: 'Check an interaction',
    question: 'Could my supplement interact with my prescription?',
    icon: ShieldCheck,
  },
]

export function Welcome({ onSend }: { onSend: (message: string) => void }) {
  return (
    <section className="welcome mx-auto flex w-full max-w-[740px] flex-col items-center px-5 py-5 text-center sm:px-8 sm:py-10">
      <div className="hero-mark mb-4 sm:mb-6" aria-hidden="true">
        <BrandMark className="size-11 text-[22px] sm:size-16 sm:text-[31px]" />
      </div>
      <h1 className="max-w-[650px] text-[clamp(2.2rem,5vw,3.45rem)] font-semibold leading-[1.03] tracking-[-0.07em] text-ink">
        Make sense of your <span className="text-pine">supplements.</span>
      </h1>
      <p className="welcome-copy mt-3 max-w-[420px] text-sm leading-[1.5] text-muted sm:mt-5 sm:text-base">
        Ask about ingredients, labels, or potential interactions. See the evidence behind each answer.
      </p>
      <div className="welcome-starters mt-5 grid w-full grid-cols-1 gap-2.5 sm:mt-10 sm:grid-cols-3">
        {starters.map(({ label, question, icon: Icon }) => (
          <button
            className="group relative grid min-h-[68px] grid-cols-[auto_1fr_auto] items-center gap-2.5 rounded-[18px] border border-line bg-paper p-2.5 text-left transition hover:border-pine/40 hover:bg-leaf sm:flex sm:min-h-[142px] sm:flex-col sm:items-start sm:gap-3 sm:p-4"
            key={label}
            onClick={() => onSend(question)}
          >
            <span className="inline-flex size-9 items-center justify-center rounded-xl bg-sage text-pine">
              <Icon size={18} strokeWidth={1.65} aria-hidden="true" />
            </span>
            <span className="block">
              <span className="block text-[13px] font-bold leading-5 text-ink">{label}</span>
              <span className="block text-xs leading-[1.5] text-muted sm:mt-1">{question}</span>
            </span>
            <ArrowUpRight className="text-pine transition group-hover:translate-x-0.5 group-hover:-translate-y-0.5 sm:absolute sm:top-4 sm:right-4" size={16} aria-hidden="true" />
          </button>
        ))}
      </div>
    </section>
  )
}
