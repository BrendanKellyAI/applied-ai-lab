# T-017: The receipt says 11/03/2021

**Photos (angled):** T-017-receipt.png, T-017-rating-plate.png

**They show:** serial LT12-45699, purchase date 2021-03-11.

## Read the photo (reference)

- `lookup_order` {"customer_email": "joanna.brennan.624@example.test", "product": "Lumen smart thermostat"}
  - returned: `{"orders": []}`
- `check_warranty` {"serial": "LT12-45699", "purchase_date": "2021-11-03"}
  - returned: `{"serial": "LT12-45699", "product": "Lumen smart thermostat", "bought_from": "another shop", "delivery_date": "2021-11-03", "plan": "none", "price": 180.0, "cover_ends": "2025-08-03", "in_cover_today": false, "days_since_delivery": 1825, "d`
- `read_past_cases` {"customer_email": "joanna.brennan.624@example.test"}
  - returned: `{"cases": [{"case_ref": "PC-00062", "serial": "OH90-16741", "fault": "not_heating", "opened": "2026-09-12", "status": "closed", "outcome": "repair_booked", "goodwill_amount": null, "summary": "Reported not heating; a warranty repair was com`
- `close_case` {"serial": "LT12-45699", "decision": "decline", "reason": "out_of_cover"}
  - returned: `{"status": "closed", "serial": "LT12-45699", "open_appliances": []}`

**Fields:** serial read right, purchase date read wrong. **Resolved.**

## Read at low detail

- `check_warranty` {"serial": "LT12-45699", "purchase_date": "2021-03-11"}
  - returned: `{"serial": "LT12-45699", "product": "Lumen smart thermostat", "bought_from": "another shop", "delivery_date": "2021-03-11", "plan": "none", "price": 180.0, "cover_ends": "2024-12-11", "in_cover_today": false, "days_since_delivery": 2062, "d`
- `read_past_cases` {"customer_email": "joanna.brennan.624@example.test"}
  - returned: `{"cases": [{"case_ref": "PC-00062", "serial": "OH90-16741", "fault": "not_heating", "opened": "2026-09-12", "status": "closed", "outcome": "repair_booked", "goodwill_amount": null, "summary": "Reported not heating; a warranty repair was com`
- `close_case` {"serial": "LT12-45699", "decision": "decline", "reason": "out_of_cover"}
  - returned: `{"status": "closed", "serial": "LT12-45699", "open_appliances": []}`

**Fields:** serial read right, purchase date read right. **Resolved.**
