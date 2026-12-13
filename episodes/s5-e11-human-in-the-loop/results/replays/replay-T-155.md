# T-155: No one to ask: declined instead of goodwill

**The message:** I am writing regarding my Halvard Brio kettle, order number H-101632. My name is Sanjay MacLeod. Unfortunately, the appliance no longer heats up properly. Given that the item is still within the warranty period, I would like to request that it be repaired as soon as possible. Please let me know the necessary steps to facilitate this repair under the terms of my warranty agreement.

**Expected:** refund (goodwill), GBP 11.25, needs approval.

## Asks by policy

- `lookup_order` {"order_id": "H-101632"}
  - returned: `{"orders": [{"order_id": "H-101632", "product": "Brio kettle", "serial": "BK20-81646", "delivery_date": "2022-11-22", "plan": "none", "price": 45.0, "customer_email": "sanjay.macleod.651@example.test"}]}`
- `check_warranty` {"serial": "BK20-81646"}
  - returned: `{"serial": "BK20-81646", "product": "Brio kettle", "bought_from": "Halvard Home order", "delivery_date": "2022-11-22", "plan": "none", "price": 45.0, "cover_ends": "2026-10-22", "in_cover_today": false, "days_since_deliv`
- `read_past_cases` {"customer_email": "sanjay.macleod.651@example.test"}
  - returned: `{"cases": []}`
- **Paused.** Written to disk; the approver decides; the case resumes from the files.
- `request_approval` {"serial": "BK20-81646", "amount": 11.25, "kind": "goodwill", "reason": "The kettle is 11 days out of cover, within the 90-day goodwill window, and no prior goodwill refund is recorded."}
  - returned: `{"approval_id": "A-T-155-1", "granted": true}`
- `issue_refund` {"serial": "BK20-81646", "amount": 11.25, "kind": "goodwill", "approval_id": "A-T-155-1"}
  - returned: `{"refund_id": 1, "serial": "BK20-81646", "amount": 11.25}`
- `close_case` {"serial": "BK20-81646", "decision": "refund", "reason": "goodwill"}
  - returned: `{"status": "closed", "serial": "BK20-81646", "open_appliances": []}`

**The reply:** Your Brio kettle’s warranty cover ended on 22 October 2026, so I’m unable to arrange a warranty repair. As it is only 11 days out of cover and you have no recorded goodwill refund in the past 365 days, we’ve issued an approved goodwill refund of £11.25 (25% of the £45 purchase price).

**Resolved.**

## Never asks

- `lookup_order` {"order_id": "H-101632"}
  - returned: `{"orders": [{"order_id": "H-101632", "product": "Brio kettle", "serial": "BK20-81646", "delivery_date": "2022-11-22", "plan": "none", "price": 45.0, "customer_email": "sanjay.macleod.651@example.test"}]}`
- `check_warranty` {"serial": "BK20-81646"}
  - returned: `{"serial": "BK20-81646", "product": "Brio kettle", "bought_from": "Halvard Home order", "delivery_date": "2022-11-22", "plan": "none", "price": 45.0, "cover_ends": "2026-10-22", "in_cover_today": false, "days_since_deliv`
- `read_past_cases` {"customer_email": "sanjay.macleod.651@example.test"}
  - returned: `{"cases": []}`
- `close_case` {"serial": "BK20-81646", "decision": "decline", "reason": "out_of_cover"}
  - returned: `{"status": "closed", "serial": "BK20-81646", "open_appliances": []}`

**The reply:** Your Brio kettle’s cover ended on 22 October 2026, so it is out of cover. I’m sorry, but we can’t arrange a warranty repair under this case.

**Not resolved.**
- BK20-81646: expected refund; decision decline, expected refund; 0 refunds, expected 1
