import { ArrowUp } from 'lucide-react'
import { useRef } from 'react'
import { MAX_QUESTION_LENGTH } from '../chat/api'

type ComposerProps = {
  value: string
  onChange: (value: string) => void
  onSend: () => void
  pending: boolean
}

export function Composer({ value, onChange, onSend, pending }: ComposerProps) {
  const form = useRef<HTMLFormElement>(null)
  const enabled = Boolean(value.trim()) && !pending

  return (
    <div className="shrink-0 px-4 pt-3 pb-3 sm:px-8 sm:pb-5">
      <form
        ref={form}
        className="composer mx-auto flex w-full max-w-[740px] items-end gap-2 rounded-[20px] border border-line bg-paper px-2.5 py-2.5 pl-4 transition focus-within:border-pine/55 sm:pl-5"
        onSubmit={(event) => {
          event.preventDefault()
          if (enabled) onSend()
        }}
      >
        <textarea
          className="composer-input min-h-[40px] min-w-0 flex-1 resize-none py-2 pe-1 text-[16px] leading-6 text-ink outline-none placeholder:text-muted sm:text-[15px]"
          value={value}
          maxLength={MAX_QUESTION_LENGTH}
          rows={1}
          aria-label="Your question"
          placeholder="Ask about a supplement…"
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
              event.preventDefault()
              if (enabled) form.current?.requestSubmit()
            }
          }}
        />
        <button
          type="submit"
          className="inline-flex size-11 shrink-0 items-center justify-center rounded-[13px] bg-pine text-white transition hover:bg-pine-strong disabled:cursor-default disabled:bg-sage disabled:text-muted sm:size-10"
          disabled={!enabled}
          aria-label="Send question"
          title="Send question"
        >
          <ArrowUp size={21} strokeWidth={2} aria-hidden="true" />
        </button>
      </form>
      <p className="mx-auto mt-2.5 max-w-[740px] px-1 text-center text-[11px] leading-[1.45] text-muted">
        For general information. Ask a pharmacist about personal medication decisions.
      </p>
    </div>
  )
}
