import type { QueueItem } from "@/shared/api/riskTypes";
import { CAUSE_LABEL } from "@/shared/lib/risk";

const normalise = (value: string) =>
  value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();

/** Everything a person might type to find an order, as one searchable string. */
function haystack(o: QueueItem): string {
  return normalise(
    [
      o.order_number,
      o.order_number.replace(/^CTC-0*/, ""), // "5038" finds CTC-05038
      o.property_address,
      o.processor,
      o.loan_type,
      o.loan_purpose,
      o.current_status,
      CAUSE_LABEL[o.cause],
      o.top_reason,
    ].join(" "),
  );
}

/**
 * Keeps the orders that contain every word of the query (order number, address, processor,
 * loan type, status, likely cause or biggest issue). Order is preserved, so the list stays
 * riskiest first. An empty query keeps everything.
 */
export function searchOrders(orders: readonly QueueItem[], query: string): QueueItem[] {
  const words = normalise(query).split(" ").filter(Boolean);
  if (words.length === 0) return [...orders];
  return orders.filter((o) => {
    const text = haystack(o);
    return words.every((w) => text.includes(w));
  });
}
