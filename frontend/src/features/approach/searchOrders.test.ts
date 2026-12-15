import { describe, expect, it } from "vitest";

import type { QueueItem } from "@/shared/api/riskTypes";

import { searchOrders } from "./searchOrders";

const order = (over: Partial<QueueItem>): QueueItem =>
  ({
    order_number: "CTC-05038",
    property_address: "737 Pelican Bay Lane, Boise ID",
    processor: "Dana Ortiz",
    loan_type: "CONVENTIONAL",
    loan_purpose: "PURCHASE",
    current_status: "CURATIVE",
    cause: "TITLE",
    top_reason: "Oldest open title item: 23 days",
    ...over,
  }) as QueueItem;

const orders = [
  order({}),
  order({
    order_number: "CTC-05033",
    property_address: "497 Harbor View Place, Atlanta GA",
    loan_type: "FHA",
    cause: "DOCUMENTS",
    top_reason: "Closing documents outstanding: 1",
  }),
];

describe("searchOrders", () => {
  it("keeps everything for an empty query", () => {
    expect(searchOrders(orders, "  ")).toHaveLength(2);
  });
  it("finds an order by its full or short number", () => {
    expect(searchOrders(orders, "ctc-05033").map((o) => o.order_number)).toEqual(["CTC-05033"]);
    expect(searchOrders(orders, "5038").map((o) => o.order_number)).toEqual(["CTC-05038"]);
  });
  it("matches address, loan type and cause, requiring every word", () => {
    expect(searchOrders(orders, "atlanta fha")).toHaveLength(1);
    expect(searchOrders(orders, "documents")).toHaveLength(1);
    expect(searchOrders(orders, "boise fha")).toHaveLength(0);
  });
});
