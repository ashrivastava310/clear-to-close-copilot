import * as Dialog from "@radix-ui/react-dialog";
import { useMutation } from "@tanstack/react-query";
import { Command } from "cmdk";
import {
  ArrowLeft,
  ArrowRight,
  FileSearch,
  LayoutDashboard,
  ListOrdered,
  Palette,
  Sparkles,
} from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { useQueue } from "@/features/approach";
import { postAsk } from "@/shared/api/assistant";
import type { QueueItem } from "@/shared/api/riskTypes";
import { engineLabel } from "@/shared/lib/engine";
import { useElapsedSeconds } from "@/shared/lib/useElapsedSeconds";
import { daysLabel } from "@/shared/lib/format";
import { ErrorMessage, RiskBadge } from "@/shared/ui";

import styles from "./CommandPalette.module.css";
import { looksLikeQuestion } from "./looksLikeQuestion";
import { matchOrders } from "./matchOrders";

const PAGES = [
  { to: "/", label: "Go to Approach", icon: LayoutDashboard },
  { to: "/orders", label: "Go to Orders", icon: ListOrdered },
  { to: "/kit", label: "Go to Design kit", icon: Palette },
];

const EXAMPLES = [
  "Which high-risk title orders close this week?",
  "What should I focus on first?",
  "How many FHA orders close within 5 days?",
];

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

function OrderRow({ o }: { o: QueueItem }) {
  return (
    <>
      <span className={styles.number}>{o.order_number}</span>
      <span className={styles.address}>{o.property_address}</span>
      <span className={styles.meta}>{daysLabel(o.days_to_close)}</span>
      <RiskBadge tier={o.tier} />
    </>
  );
}

/** Ctrl/⌘+K: find an order or page, or ask the Copilot a question about open orders. */
export function CommandPalette({ open, onOpenChange }: Props) {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [asked, setAsked] = useState<string | null>(null);
  const queue = useQueue();
  const ask = useMutation({ mutationFn: postAsk });
  const waited = useElapsedSeconds(ask.isPending);

  const all = queue.data ?? [];
  const byNumber = new Map(all.map((o) => [o.order_number, o]));
  const orders = matchOrders(all, query);
  const pages = PAGES.filter((p) => p.label.toLowerCase().includes(query.trim().toLowerCase()));
  const question = query.trim();
  const showAsk = question.length >= 2;
  const askFirst = looksLikeQuestion(question) || orders.length === 0;

  const close = () => {
    onOpenChange(false);
    setQuery("");
    setAsked(null);
    ask.reset();
  };
  const go = (to: string) => {
    close();
    navigate(to);
  };
  const submit = (text: string) => {
    setQuery(text);
    setAsked(text);
    ask.mutate(text);
  };

  const askGroup = showAsk && (
    <Command.Group heading="Ask the Copilot">
      <Command.Item
        value="ask"
        onSelect={() => {
          submit(question);
        }}
        className={styles.item}
      >
        <Sparkles size={16} aria-hidden="true" className={styles.spark} />
        <span className={styles.address}>
          Ask: <b>“{question}”</b>
        </span>
        <span className={styles.meta}>Enter</span>
      </Command.Item>
    </Command.Group>
  );

  const answerView = asked !== null && (
    <div className={styles.answer} aria-live="polite">
      <button
        type="button"
        className={styles.backLink}
        onClick={() => {
          setAsked(null);
          ask.reset();
        }}
      >
        <ArrowLeft size={14} aria-hidden="true" /> Back to search
      </button>
      <p className={styles.question}>{asked}</p>
      {ask.isPending && (
        <p className={styles.thinking} role="status">
          Looking at your open orders…{waited >= 2 ? ` ${waited} s` : ""}
          {waited >= 4 && " · a local AI model can take up to half a minute"}
        </p>
      )}
      {ask.error && <ErrorMessage error={ask.error} />}
      {ask.data && (
        <>
          <p className={styles.answerText}>{ask.data.answer}</p>
          <p className={styles.engine}>{engineLabel(ask.data.engine)} · synthetic data</p>
        </>
      )}
    </div>
  );

  return (
    <Dialog.Root
      open={open}
      onOpenChange={(next) => {
        if (next) onOpenChange(true);
        else close();
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className={styles.overlay} />
        <Dialog.Content className={styles.content} aria-describedby={undefined}>
          <Dialog.Title className="sr-only">Find an order or ask the Copilot</Dialog.Title>
          <Command
            shouldFilter={false}
            label="Find an order or ask the Copilot"
            className={styles.command}
          >
            <div className={styles.inputRow}>
              <FileSearch size={18} aria-hidden="true" />
              <Command.Input
                value={query}
                onValueChange={(value) => {
                  setQuery(value);
                  if (asked !== null) {
                    setAsked(null);
                    ask.reset();
                  }
                }}
                placeholder="Find an order, or ask: “which title orders close this week?”"
                className={styles.input}
                maxLength={500}
                autoFocus
              />
              <kbd className={styles.esc}>Esc</kbd>
            </div>
            <Command.List className={styles.list}>
              {asked !== null ? (
                <>
                  {answerView}
                  {ask.data && ask.data.order_numbers.length > 0 && (
                    <Command.Group heading="Orders in this answer">
                      {ask.data.order_numbers.map((n) => {
                        const o = byNumber.get(n);
                        return (
                          <Command.Item
                            key={n}
                            value={`answer:${n}`}
                            onSelect={() => {
                              go(`/orders/${n}`);
                            }}
                            className={styles.item}
                          >
                            {o ? <OrderRow o={o} /> : <span className={styles.number}>{n}</span>}
                          </Command.Item>
                        );
                      })}
                    </Command.Group>
                  )}
                </>
              ) : (
                <>
                  {queue.isPending && <Command.Loading>Loading open orders…</Command.Loading>}
                  {queue.isError && (
                    <div className={styles.empty}>
                      Couldn’t load orders. Is the backend running?
                    </div>
                  )}
                  {askFirst && askGroup}
                  {orders.length > 0 && (
                    <Command.Group heading={query ? "Orders" : "Riskiest open orders"}>
                      {orders.map((o) => (
                        <Command.Item
                          key={o.order_number}
                          value={o.order_number}
                          onSelect={() => {
                            go(`/orders/${o.order_number}`);
                          }}
                          className={styles.item}
                        >
                          <OrderRow o={o} />
                        </Command.Item>
                      ))}
                    </Command.Group>
                  )}
                  {!askFirst && askGroup}
                  {!question && (
                    <Command.Group heading="Try asking">
                      {EXAMPLES.map((example) => (
                        <Command.Item
                          key={example}
                          value={`example:${example}`}
                          onSelect={() => {
                            submit(example);
                          }}
                          className={styles.item}
                        >
                          <Sparkles size={16} aria-hidden="true" className={styles.spark} />
                          <span className={styles.address}>{example}</span>
                        </Command.Item>
                      ))}
                    </Command.Group>
                  )}
                  {pages.length > 0 && (
                    <Command.Group heading="Pages">
                      {pages.map(({ to, label, icon: Icon }) => (
                        <Command.Item
                          key={to}
                          value={`page:${to}`}
                          onSelect={() => {
                            go(to);
                          }}
                          className={styles.item}
                        >
                          <Icon size={16} aria-hidden="true" />
                          <span className={styles.address}>{label}</span>
                          <ArrowRight size={14} aria-hidden="true" className={styles.meta} />
                        </Command.Item>
                      ))}
                    </Command.Group>
                  )}
                </>
              )}
            </Command.List>
          </Command>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
