type BrandMarkProps = {
  className?: string
}

export function BrandMark({ className = '' }: BrandMarkProps) {
  return (
    <span
      aria-hidden="true"
      className={`inline-flex shrink-0 items-center justify-center rounded-[32%] bg-pine font-semibold leading-none tracking-[-0.09em] text-white ${className}`}
    >
      Rx
    </span>
  )
}
