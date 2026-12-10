import type { QueueItem } from "@/shared/api/riskTypes";

const normalise = (value: string) =>
  value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();

/**
 * Ranks open orders against a free-text query.
 *
 * Order numbers win (typing "1234" finds CTC-01234), then address, then processor.
 * Every query word must appear somewhere; an empty query keeps the riskiest first.
 */
export function matchOrders(orders: readonly QueueItem[], query: string, limit = 8): QueueItem[] {
  const words = normalise(query).split(" ").filter(Boolean);
  if (words.length === 0) {
    return [...orders].sort((a, b) => b.probability - a.probability).slice(0, limit);
  }

  const scored: { order: QueueItem; score: number }[] = [];
  for (const order of orders) {
    const number = normalise(order.order_number);
    const address = normalise(order.property_address);
    const processor = normalise(order.processor);
    let score = 0;
    let matchedAll = true;
    for (const word of words) {
      if (number.includes(word)) score += 3;
      else if (address.includes(word)) score += address.startsWith(word) ? 2.5 : 2;
      else if (processor.includes(word)) score += 1;
      else {
        matchedAll = false;
        break;
      }
    }
    if (matchedAll) scored.push({ order, score: score + order.probability });
  }
  return scored
    .sort((a, b) => b.score - a.score)
    .slice(0, limit)
    .map((entry) => entry.order);
}
