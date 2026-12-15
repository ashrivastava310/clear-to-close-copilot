import { Download, FileText, Sparkles, Upload } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { type DragEvent, useId, useRef, useState } from "react";

import { assistantKeys, fetchAssistantStatus } from "@/shared/api/assistant";
import type { ExtractedItem, TitleItemType } from "@/shared/api/assistantTypes";
import { engineLabel } from "@/shared/lib/engine";
import { percent } from "@/shared/lib/risk";
import { useElapsedSeconds } from "@/shared/lib/useElapsedSeconds";
import { Button, ErrorMessage } from "@/shared/ui";

import styles from "./TitleReaderPanel.module.css";
import { downloadSample, useReadCommitment } from "./useTitleReader";

const exactMoney = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });

const TYPE_LABEL: Record<TitleItemType, string> = {
  REQUIREMENT: "Requirement",
  LIEN: "Lien",
  JUDGMENT: "Judgment",
  TAX_LIEN: "Tax lien",
  EXCEPTION: "Exception",
};

function ItemRow({ item }: { item: ExtractedItem }) {
  return (
    <li className={styles.item}>
      <span className={styles.type} data-type={item.item_type}>
        {TYPE_LABEL[item.item_type]}
      </span>
      <span>{item.description}</span>
      {item.amount && (
        <span className={styles.amount}>{exactMoney.format(Number(item.amount))}</span>
      )}
    </li>
  );
}

/** Reads a title commitment into open work on the order, then shows how the risk moved. */
export function TitleReaderPanel({ orderNumber }: { orderNumber: string }) {
  const read = useReadCommitment(orderNumber);
  const status = useQuery({
    queryKey: assistantKeys.status,
    queryFn: ({ signal }) => fetchAssistantStatus(signal),
    staleTime: Infinity,
  });
  const usesModel = status.data !== undefined && status.data.engine !== "offline";
  const waited = useElapsedSeconds(read.isPending);
  const input = useRef<HTMLInputElement>(null);
  const inputId = useId();
  const [dragging, setDragging] = useState(false);
  const [downloadError, setDownloadError] = useState<unknown>(null);

  const onDrop = (event: DragEvent) => {
    event.preventDefault();
    setDragging(false);
    const file = event.dataTransfer.files.item(0);
    if (file) read.mutate(file);
  };

  const result = read.data;
  const work = result?.items.filter((i) => i.item_type !== "EXCEPTION") ?? [];
  const exceptions = (result?.items.length ?? 0) - work.length;
  const before = result?.probability_before;
  const after = result?.probability_after;

  return (
    <section aria-labelledby="title-reader-title" className={styles.panel}>
      <h2 id="title-reader-title">Title commitment</h2>
      <div
        className={styles.drop}
        data-dragging={dragging}
        data-busy={read.isPending}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => {
          setDragging(false);
        }}
        onDrop={onDrop}
      >
        <FileText size={22} aria-hidden="true" className={styles.dropIcon} />
        <div className={styles.dropText}>
          <b role={read.isPending ? "status" : undefined}>
            {read.isPending
              ? `Reading the commitment${usesModel ? " with the AI model" : ""}…${waited >= 2 ? ` ${waited} s` : ""}`
              : "Drop a commitment here"}
          </b>
          <span>
            {read.isPending && usesModel
              ? "On a laptop this can take up to half a minute. If the model is slower, the built-in reader finishes the job."
              : "The Copilot pulls the Schedule B requirements, liens and judgments onto this order and re-scores it. .txt or text PDF, synthetic data only."}
          </span>
        </div>
        <div className={styles.actions}>
          <input
            ref={input}
            id={inputId}
            type="file"
            aria-label="Upload a title commitment (.txt or PDF)"
            accept=".txt,.pdf,text/plain,application/pdf"
            className="sr-only"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) read.mutate(file);
              e.target.value = "";
            }}
          />
          <Button
            variant="primary"
            disabled={read.isPending}
            onClick={() => {
              read.mutate("sample");
            }}
          >
            <Sparkles size={15} aria-hidden="true" /> Read sample commitment
          </Button>
          <Button
            disabled={read.isPending}
            onClick={() => {
              input.current?.click();
            }}
          >
            <Upload size={15} aria-hidden="true" /> Upload file
          </Button>
          <Button
            variant="ghost"
            onClick={() => {
              setDownloadError(null);
              downloadSample(orderNumber).catch(setDownloadError);
            }}
          >
            <Download size={15} aria-hidden="true" /> Sample .txt
          </Button>
        </div>
      </div>

      {read.error && !(read.error instanceof DOMException) && <ErrorMessage error={read.error} />}
      {downloadError !== null && <ErrorMessage error={downloadError} />}

      {result && (
        <div className={styles.result} aria-live="polite">
          <p className={styles.summary}>
            Read <b>{result.items.length} items</b> from {result.file_name}.{" "}
            {result.new_items > 0 ? (
              <>
                <b className={styles.new}>{result.new_items} new</b> added to open work
              </>
            ) : (
              "Nothing new: every item was already on the order"
            )}
            {before != null && after != null && (
              <>
                {" · "}risk {percent(before)}% → <b>{percent(after)}%</b>
              </>
            )}
            .
          </p>
          <ul className={styles.items}>
            {work.map((item) => (
              <ItemRow key={item.description} item={item} />
            ))}
          </ul>
          <p className={styles.meta}>
            {exceptions > 0 && `${exceptions} standard exceptions noted, no action needed. `}
            {engineLabel(result.engine)}.
          </p>
        </div>
      )}
    </section>
  );
}
