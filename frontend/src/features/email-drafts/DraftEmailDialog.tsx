import * as Dialog from "@radix-ui/react-dialog";
import { useMutation } from "@tanstack/react-query";
import { Check, Copy, Mail, RefreshCw, X } from "lucide-react";
import { useEffect, useState } from "react";

import { postDraft } from "@/shared/api/assistant";
import type { ResolutionKey } from "@/shared/api/riskTypes";
import { engineLabel } from "@/shared/lib/engine";
import { Button, ErrorMessage } from "@/shared/ui";

import styles from "./DraftEmailDialog.module.css";

interface Props {
  orderNumber: string;
  action: ResolutionKey;
  actionTitle: string;
}

/** "Draft email" button + dialog. The draft is editable and copyable; nothing is ever sent. */
export function DraftEmailButton({ orderNumber, action, actionTitle }: Props) {
  const [open, setOpen] = useState(false);
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [copied, setCopied] = useState(false);
  const draft = useMutation({
    mutationFn: () => postDraft(orderNumber, action),
    onSuccess: (d) => {
      setSubject(d.subject);
      setBody(d.body);
    },
  });

  useEffect(() => {
    if (!copied) return undefined;
    const timer = window.setTimeout(() => {
      setCopied(false);
    }, 1800);
    return () => {
      window.clearTimeout(timer);
    };
  }, [copied]);

  const copy = async () => {
    await navigator.clipboard.writeText(`Subject: ${subject}\n\n${body}`);
    setCopied(true);
  };
  const mailto = `mailto:?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;

  return (
    <Dialog.Root
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        if (next && !draft.data && !draft.isPending) draft.mutate();
      }}
    >
      <Dialog.Trigger asChild>
        <Button variant="ghost">
          <Mail size={15} aria-hidden="true" /> Draft email
        </Button>
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className={styles.overlay} />
        <Dialog.Content className={styles.content}>
          <header className={styles.head}>
            <div>
              <Dialog.Title className={styles.title}>{actionTitle}</Dialog.Title>
              <Dialog.Description className={styles.description}>
                Draft for {orderNumber}
                {draft.data ? ` · to ${draft.data.recipient}` : ""}. Review and edit before you send
                it from your own mail.
              </Dialog.Description>
            </div>
            <Dialog.Close className={styles.close} aria-label="Close">
              <X size={18} />
            </Dialog.Close>
          </header>

          {draft.isPending && <p className={styles.loading}>Drafting…</p>}
          {draft.error && <ErrorMessage error={draft.error} />}
          {draft.data && (
            <>
              <label className={styles.label}>
                Subject
                <input
                  className={styles.input}
                  value={subject}
                  onChange={(e) => {
                    setSubject(e.target.value);
                  }}
                />
              </label>
              <label className={styles.label}>
                Message
                <textarea
                  className={styles.textarea}
                  value={body}
                  rows={14}
                  onChange={(e) => {
                    setBody(e.target.value);
                  }}
                />
              </label>
              <footer className={styles.foot}>
                <span className={styles.engine}>{engineLabel(draft.data.engine)}</span>
                <Button
                  variant="ghost"
                  onClick={() => {
                    draft.mutate();
                  }}
                >
                  <RefreshCw size={15} aria-hidden="true" /> Redraft
                </Button>
                <a className={styles.mail} href={mailto}>
                  <Mail size={15} aria-hidden="true" /> Open in mail app
                </a>
                <Button
                  variant="primary"
                  onClick={() => {
                    void copy();
                  }}
                >
                  {copied ? (
                    <Check size={15} aria-hidden="true" />
                  ) : (
                    <Copy size={15} aria-hidden="true" />
                  )}
                  {copied ? "Copied" : "Copy"}
                </Button>
              </footer>
            </>
          )}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
