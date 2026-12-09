import { useEffect, useRef } from 'react'
import type { ReactNode } from 'react'

type DrawerProps = {
  side: 'left' | 'right'
  label: string
  onClose: () => void
  children: ReactNode
}

export function Drawer({ side, label, onClose, children }: DrawerProps) {
  const dialog = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const element = dialog.current
    if (element && !element.open) element.showModal()
    return () => {
      if (element?.open) element.close()
    }
  }, [])

  return (
    <dialog
      ref={dialog}
      aria-label={label}
      className={`drawer ${side === 'left' ? 'drawer-left' : 'drawer-right'}`}
      onCancel={(event) => {
        event.preventDefault()
        onClose()
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
    >
      {children}
    </dialog>
  )
}
