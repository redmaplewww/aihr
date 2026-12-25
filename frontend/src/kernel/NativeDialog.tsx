// TRACE: M0-FN-05 -> docs/modules/M0-kernel-studio/functional.md

import React, { useEffect, useRef } from "react";

interface NativeDialogProps {
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
}

export function NativeDialog({ open, title, onClose, children }: NativeDialogProps) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);

  useEffect(() => {
    const el = dialogRef.current;
    if (!el) return;
    if (open && !el.open) {
      el.showModal();
    } else if (!open && el.open) {
      el.close();
    }
  }, [open]);

  return (
    <dialog
      ref={dialogRef}
      className="native-dialog"
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      onClick={(e) => {
        if (e.target === dialogRef.current) {
          onClose();
        }
      }}
    >
      <div className="dialog-header">
        <h3 className="dialog-title">{title}</h3>
        <button type="button" className="btn-secondary" onClick={onClose}>
          关闭
        </button>
      </div>
      <div className="dialog-body">{children}</div>
    </dialog>
  );
}
