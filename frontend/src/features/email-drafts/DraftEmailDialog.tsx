import * as Dialog from "@radix-ui/react-dialog";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Check, Copy, Mail, RefreshCw, X, Zap } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { assistantKeys, fetchAssistantStatus, postDraft } from "@/shared/api/assistant";
import { fetchDossier, riskKeys } from "@/shared/api/risk";
import type { ResolutionKey } from "@/shared/api/riskTypes";
import { engineLabel } from "@/shared/lib/engine";
import { daysLabel, shortDate } from "@/shared/lib/format";
import { percent } from "@/shared/lib/risk";
import { useElapsedSeconds } from "@/shared/lib/useElapsedSeconds";
import { Button, ErrorMessage } from "@/shared/ui";

import styles from "./DraftEmailDialog.module.css";
import { engineTone, previewBlocks } from "./emailPreview";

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
  const [copyBlocked, setCopyBlocked] = useState(false);
  const bodyRef = useRef<HTMLTextAreaElement>(null);
  const inFlight = useRef<AbortController | null>(null);
  const status = useQuery({
    queryKey: assistantKeys.status,
    queryFn: ({ signal }) => fetchAssistantStatus(signal),
    staleTime: Infinity,
  });
  // The order summary in the header. Both pages that open this dialog have already loaded it.
  const dossier = useQuery({
    queryKey: riskKeys.dossier(orderNumber),
    queryFn: ({ signal }) => fetchDossier(orderNumber, signal),
    staleTime: 60_000,
    enabled: open,
  });
  const order = dossier.data?.summary;
  const usesModel = status.data !== undefined && status.data.engine !== "offline";
  const draft = useMutation({
    // Starting a new draft cancels the one still waiting, so a late answer never replaces it.
    mutationFn: (quick: boolean) => {
      inFlight.current?.abort();
      const controller = new AbortController();
      inFlight.current = controller;
      return postDraft(orderNumber, action, { quick, signal: controller.signal });
    },
    onSuccess: (d) => {
      setSubject(d.subject);
      setBody(d.body);
    },
  });
  const waited = useElapsedSeconds(draft.isPending);
  const cancelled = draft.error instanceof DOMException && draft.error.name === "AbortError";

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
    try {
      await navigator.clipboard.writeText(`Subject: ${subject}\n\n${body}`);
      setCopyBlocked(false);
      setCopied(true);
    } catch {
      // Some browsers and company policies block the clipboard: select the text instead.
      setCopyBlocked(true);
      bodyRef.current?.focus();
      bodyRef.current?.select();
    }
  };
  const mailto = `mailto:?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;

  return (
    <Dialog.Root
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        if (next && !draft.data) draft.mutate(false);
        if (!next && draft.isPending) {
          inFlight.current?.abort();
          draft.reset();
        }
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
            <div className={styles.context} data-tier={order?.tier}>
              {order && (
                <span className={styles.orb} data-tier={order.tier} aria-hidden="true">
                  {percent(order.probability)}%
                </span>
              )}
              <div className={styles.contextText}>
                <Dialog.Title className={styles.title}>{actionTitle}</Dialog.Title>
                <Dialog.Description asChild>
                  <div className={styles.description}>
                    <span>
                      {orderNumber}
                      {order && ` · ${order.property_address}`}
                    </span>
                    <span>
                      {order &&
                        `Closes ${shortDate(order.scheduled_close)} · ${daysLabel(order.days_to_close)}`}
                      {order && draft.data && " · "}
                      {draft.data && `to the ${draft.data.recipient.toLowerCase()}`}
                    </span>
                    {order && (
                      <span className="visually-hidden">
                        Predicted delay risk {percent(order.probability)}%.
                      </span>
                    )}
                  </div>
                </Dialog.Description>
              </div>
            </div>
            <Dialog.Close className={styles.close} aria-label="Close">
              <X size={18} />
            </Dialog.Close>
          </header>

          <div className={styles.split}>
            <section className={styles.edit} aria-label="Edit the draft">
              <p className={styles.overline}>Edit</p>
              {draft.isPending && (
                <>
                  <div className={styles.wait} role="status">
                    <span className={styles.spinner} aria-hidden="true" />
                    <div className={styles.waitText}>
                      <b>{usesModel ? "Writing the draft with the AI model…" : "Drafting…"}</b>
                      {usesModel && waited >= 2 && (
                        <span>
                          {waited} s. On a laptop this can take up to half a minute; after that you
                          get the template.
                        </span>
                      )}
                    </div>
                    {usesModel && waited >= 3 && (
                      <Button
                        variant="ghost"
                        onClick={() => {
                          draft.mutate(true);
                        }}
                      >
                        <Zap size={15} aria-hidden="true" /> Use the quick template
                      </Button>
                    )}
                  </div>
                  <Skeleton />
                </>
              )}
              {draft.error && !cancelled && (
                <div className={styles.failed}>
                  <ErrorMessage error={draft.error} />
                  <Button
                    onClick={() => {
                      draft.mutate(false);
                    }}
                  >
                    <RefreshCw size={15} aria-hidden="true" /> Try again
                  </Button>
                </div>
              )}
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
                  <label className={`${styles.label} ${styles.grow}`}>
                    Message
                    <textarea
                      ref={bodyRef}
                      className={styles.textarea}
                      value={body}
                      onChange={(e) => {
                        setBody(e.target.value);
                      }}
                    />
                  </label>
                </>
              )}
            </section>

            <section className={styles.preview} aria-label="How it will look" tabIndex={0}>
              <p className={styles.overline}>How it will look · nothing is sent from here</p>
              <div className={styles.mailCard}>
                <div className={styles.mailHead}>
                  <span>
                    To: <b>{draft.data?.recipient ?? "…"}</b>
                  </span>
                  <strong className={styles.mailSubject}>
                    {draft.data ? subject || "(no subject)" : "…"}
                  </strong>
                </div>
                <div className={styles.mailBody}>
                  {draft.data ? (
                    previewBlocks(body).map((block, i) =>
                      block.kind === "list" ? (
                        <ul key={i}>
                          {block.items.map((item, j) => (
                            <li key={j}>{item}</li>
                          ))}
                        </ul>
                      ) : (
                        <p key={i}>
                          {block.lines.map((line, j) => (
                            <span key={j}>
                              {j > 0 && <br />}
                              {line}
                            </span>
                          ))}
                        </p>
                      ),
                    )
                  ) : (
                    <Skeleton short />
                  )}
                </div>
              </div>
            </section>
          </div>

          {draft.data && (
            <footer className={styles.foot}>
              {copyBlocked && (
                <p className={styles.blocked} role="alert">
                  Your browser blocked copying. The message is selected: press Ctrl+C to copy it.
                </p>
              )}
              <span className={styles.engine} data-tone={engineTone(draft.data.engine)}>
                <i aria-hidden="true" />
                {engineTone(draft.data.engine) === "model"
                  ? `Written by the AI model · ${engineLabel(draft.data.engine)}`
                  : engineTone(draft.data.engine) === "fallback"
                    ? "Template · the AI model was unavailable or too slow"
                    : "Template"}
              </span>
              <Button
                variant="ghost"
                onClick={() => {
                  draft.mutate(false);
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
          )}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

/** Grey placeholder lines while the draft is being written. */
function Skeleton({ short = false }: { short?: boolean }) {
  const widths = short ? [80, 92, 64] : [34, 92, 86, 58, 90, 44];
  return (
    <div className={styles.skeleton} aria-hidden="true">
      {widths.map((w, i) => (
        <span key={i} style={{ width: `${w}%` }} />
      ))}
    </div>
  );
}
