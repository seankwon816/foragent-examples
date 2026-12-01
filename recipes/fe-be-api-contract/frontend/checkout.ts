// Written against version 1 of the Checkout API.

export type CheckoutItem = {
  sku: string;
  quantity: number;
  unit_price: string;
};

export type Checkout = {
  id: string;
  status: 'open' | 'paid' | 'expired';
  total: string;
  currency: string;
  coupon_code?: string;
  items: CheckoutItem[];
};

export function lineTotal(item: CheckoutItem): number {
  return item.quantity * Number(item.unit_price);
}

export function summaryLine(checkout: Checkout): string {
  const coupon = checkout.coupon_code ? ` (coupon ${checkout.coupon_code})` : '';
  return `${checkout.items.length} items, ${checkout.currency} ${checkout.total}${coupon}`;
}

export function statusLabel(checkout: Checkout): string {
  switch (checkout.status) {
    case 'open':
      return 'Waiting for payment';
    case 'paid':
      return 'Paid';
    case 'expired':
      return 'Expired';
  }
}
