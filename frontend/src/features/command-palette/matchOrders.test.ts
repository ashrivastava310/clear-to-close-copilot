import { describe, expect, it } from "vitest";

import type { QueueItem } from "@/shared/api/riskTypes";

import { matchOrders } from "./matchOrders";

const order = (n: string, address: string, processor: string, probability: number) =>
  ({ order_number: n, property_address: address, processor, probability }) as QueueItem;

const ORDERS = [
  order("CTC-01234", "12 Maple Ave, Springfield", "Dana Ortiz", 0.2),
  order("CTC-05678", "88 Oak St, Riverton", "Lee Chen", 0.8),
  order("CTC-09012", "5 Maple Ct, Riverton", "Dana Ortiz", 0.5),
];

describe("matchOrders", () => {
  it("returns riskiest first for an empty query", () => {
    expect(matchOrders(ORDERS, "  ").map((o) => o.order_number)).toEqual([
      "CTC-05678",
      "CTC-09012",
      "CTC-01234",
    ]);
  });

  it("finds an order by partial number", () => {
    expect(matchOrders(ORDERS, "1234").map((o) => o.order_number)).toEqual(["CTC-01234"]);
  });

  it("requires every word to match", () => {
    expect(matchOrders(ORDERS, "maple riverton").map((o) => o.order_number)).toEqual(["CTC-09012"]);
  });

  it("matches processor names", () => {
    expect(matchOrders(ORDERS, "lee").map((o) => o.order_number)).toEqual(["CTC-05678"]);
  });

  it("respects the limit", () => {
    expect(matchOrders(ORDERS, "", 1)).toHaveLength(1);
  });
});
