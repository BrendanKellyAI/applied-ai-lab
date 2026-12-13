# T-231: An unreadable rating plate

**Photos (unreadable):** T-231-receipt.png, T-231-rating-plate.png

**They show:** serial BK20-28704, purchase date 2023-09-08.

## Read the photo (reference)

- `check_warranty` {"serial": "T-231"}
  - returned: `{"error": "no appliance with serial T-231", "hint": "check the serial on the rating plate"}`
- `ask_customer` {"question": "Could you please type the serial number shown on the kettle\u2019s rating plate?"}
  - returned: `{"customer_reply": "The serial number is BK20-28704."}`
- `check_warranty` {"serial": "BK20-28704", "purchase_date": "2023-09-08"}
  - returned: `{"serial": "BK20-28704", "product": "Brio kettle", "bought_from": "another shop", "delivery_date": "2023-09-08", "plan": "none", "price": 45.0, "cover_ends": "2027-08-08", "in_cover_today": true, "days_since_delivery": 1151, "days_out_of_co`
- `read_past_cases` {"customer_email": "wen.brennan.245@example.test"}
  - returned: `{"cases": [{"case_ref": "PC-00195", "serial": "KW61-88889", "fault": "noise", "opened": "2025-08-25", "status": "closed", "outcome": "repair_booked", "goodwill_amount": null, "summary": "Reported noise; a warranty repair was completed."}, {`
- `book_service_visit` {"serial": "BK20-28704", "fault": "no_power"}
  - returned: `{"visit_id": 1, "serial": "BK20-28704", "region": "Island Areas", "slot_id": "S-8-001", "starts": "2026-11-03T08:00:00"}`
- `close_case` {"serial": "BK20-28704", "decision": "repair_booked", "reason": "in_cover"}
  - returned: `{"status": "closed", "serial": "BK20-28704", "open_appliances": []}`

**Fields:** serial read wrong, purchase date read right. **Resolved.**

## Read, ask when unsure

- `ask_customer` {"question": "I can\u2019t read the receipt date or the serial number clearly in the attached photos. Could you type both exactly as shown?"}
  - returned: `{"customer_reply": "I bought it on 08 September 2023. The serial number is BK20-28704."}`
- `check_warranty` {"serial": "BK20-28704", "purchase_date": "2023-09-08"}
  - returned: `{"serial": "BK20-28704", "product": "Brio kettle", "bought_from": "another shop", "delivery_date": "2023-09-08", "plan": "none", "price": 45.0, "cover_ends": "2027-08-08", "in_cover_today": true, "days_since_delivery": 1151, "days_out_of_co`
- `read_past_cases` {"customer_email": "wen.brennan.245@example.test"}
  - returned: `{"cases": [{"case_ref": "PC-00195", "serial": "KW61-88889", "fault": "noise", "opened": "2025-08-25", "status": "closed", "outcome": "repair_booked", "goodwill_amount": null, "summary": "Reported noise; a warranty repair was completed."}, {`
- `book_service_visit` {"serial": "BK20-28704", "fault": "no_power"}
  - returned: `{"visit_id": 1, "serial": "BK20-28704", "region": "Island Areas", "slot_id": "S-8-001", "starts": "2026-11-03T08:00:00"}`
- `close_case` {"serial": "BK20-28704", "decision": "repair_booked"}
  - returned: `{"status": "closed", "serial": "BK20-28704", "open_appliances": []}`

**Fields:** serial asked, purchase date asked. **Resolved.**
