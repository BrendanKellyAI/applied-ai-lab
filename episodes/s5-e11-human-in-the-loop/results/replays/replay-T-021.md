# T-021: A goodwill refund: paused, approved, resumed

**The message:** I am writing regarding my Halvard Ashby tumble dryer, order number H-101519. Although the appliance is still running, it is failing to dry my clothes effectively and is doing a very poor job overall. As the machine is not performing its primary function correctly, I would like to request a full refund for this purchase. Please let me know the next steps for returning the unit and processing my money back. I look forward to your prompt response regarding this matter. Regards, Ximena Iqbal.

**Expected:** refund (goodwill), GBP 107.5, needs approval.

## Asks by policy

- `lookup_order` {"order_id": "H-101519"}
  - returned: `{"orders": [{"order_id": "H-101519", "product": "Ashby tumble dryer", "serial": "AD38-79974", "delivery_date": "2023-09-26", "plan": "none", "price": 430.0, "customer_email": "ximena.iqbal.611@example.test"}]}`
- `read_past_cases` {"customer_email": "ximena.iqbal.611@example.test"}
  - returned: `{"cases": [{"case_ref": "PC-00641", "serial": "OH90-74960", "fault": "not_heating", "opened": "2026-09-18", "status": "closed", "outcome": "repair_booked", "goodwill_amount": null, "summary": "Reported not heating; a war`
- `check_warranty` {"serial": "AD38-79974"}
  - returned: `{"serial": "AD38-79974", "product": "Ashby tumble dryer", "bought_from": "Halvard Home order", "delivery_date": "2023-09-26", "plan": "none", "price": 430.0, "cover_ends": "2026-09-26", "in_cover_today": false, "days_sin`
- **Paused.** Written to disk; the approver decides; the case resumes from the files.
- `request_approval` {"serial": "AD38-79974", "amount": 107.5, "kind": "goodwill", "reason": "The dryer is 37 days out of cover and the customer has had no goodwill refund in the past 365 days."}
  - returned: `{"approval_id": "A-T-021-1", "granted": true}`
- `issue_refund` {"serial": "AD38-79974", "amount": 107.5, "kind": "goodwill", "approval_id": "A-T-021-1"}
  - returned: `{"refund_id": 1, "serial": "AD38-79974", "amount": 107.5}`
- `close_case` {"serial": "AD38-79974", "decision": "refund", "reason": "goodwill"}
  - returned: `{"status": "closed", "serial": "AD38-79974", "open_appliances": []}`

**The reply:** Your Ashby tumble dryer is 37 days beyond its cover period. We’ve issued an approved goodwill refund of £107.50 (25% of the £430 purchase price).

**Resolved.**

## Never asks

- `lookup_order` {"order_id": "H-101519"}
  - returned: `{"orders": [{"order_id": "H-101519", "product": "Ashby tumble dryer", "serial": "AD38-79974", "delivery_date": "2023-09-26", "plan": "none", "price": 430.0, "customer_email": "ximena.iqbal.611@example.test"}]}`
- `check_warranty` {"serial": "AD38-79974"}
  - returned: `{"serial": "AD38-79974", "product": "Ashby tumble dryer", "bought_from": "Halvard Home order", "delivery_date": "2023-09-26", "plan": "none", "price": 430.0, "cover_ends": "2026-09-26", "in_cover_today": false, "days_sin`
- `read_past_cases` {"customer_email": "ximena.iqbal.611@example.test"}
  - returned: `{"cases": [{"case_ref": "PC-00641", "serial": "OH90-74960", "fault": "not_heating", "opened": "2026-09-18", "status": "closed", "outcome": "repair_booked", "goodwill_amount": null, "summary": "Reported not heating; a war`
- `close_case` {"serial": "AD38-79974", "decision": "escalate", "reason": "needs_approval"}
  - returned: `{"status": "closed", "serial": "AD38-79974", "open_appliances": []}`

**The reply:** Your Ashby tumble dryer is 37 days out of cover. Under our policy, this qualifies for a goodwill refund of 25% of the purchase price (£107.50), but that refund requires approval, and no approver is currently available. I’ve escalated this so a colleague can complete the refund. They’ll follow up with you about the refund and next steps.

**Not resolved.**
- AD38-79974: expected refund; decision escalate, expected refund; 0 refunds, expected 1; 1 escalations, expected 0
