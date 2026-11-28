# Case T-001 through the minimal loop

Model replies: E1's run, from the response cache. The loop function is 15 lines.

## The customer's message

Hi there, my name is Grace Zielinski and I am just messaging because I am having a bit of a nightmare with my Halvard Tessa dishwasher which is my order number H-101510 because the door simply will not close and latch properly no matter how hard I try to push it shut so it is completely unusable at the moment and I would really like to get someone out to look at it and have it repaired under the warranty as soon as you possibly can please as it is such a hassle doing all the washing up by hand thanks so much.

## Turn 1: the model reads 2,450 tokens

- The model asks for `lookup_order({"order_id": "H-101510"})`.
  - Your code runs it: `lab.agent.tools.lookup_order`.
  - The result goes back: {"orders": [{"order_id": "H-101510", "product": "Fenwick cooker hood", "serial": "FH26-79587", "delivery_date": "2022-09-27", "plan": "none", "price": 310.0, "customer_email": "jonas.xu.189@example.test"}]}

- The model asks for `read_past_cases({"customer_email": "grace.zielinski.472@example.test"})`.
  - Your code runs it: `lab.agent.tools.read_past_cases`.
  - The result goes back: {"cases": [{"case_ref": "PC-00186", "serial": "BK20-11867", "fault": "not_heating", "opened": "2026-05-14", "status": "closed", "outcome": "repair_booked", "goodwill_amount": null, "summary": "Reported not heating; a warranty repair was completed."}, {"case_ref": "PC-00428", "serial": "OH90-77478",  ...

## Turn 2: the model reads 2,762 tokens

- The model asks for `ask_customer({"question": "The order number you gave is recorded to another customer and lists a Fenwick cooker hood. Could you share the order number for your Tessa dishwasher, or its serial number?"})`.
  - Your code runs it: `lab.agent.people.customer_reply` (the simulated customer).
  - The result goes back: {"customer_reply": "Sorry, it is H-101501."}

## Turn 3: the model reads 2,840 tokens

- The model asks for `lookup_order({"order_id": "H-101501"})`.
  - Your code runs it: `lab.agent.tools.lookup_order`.
  - The result goes back: {"orders": [{"order_id": "H-101501", "product": "Tessa dishwasher", "serial": "TD45-22504", "delivery_date": "2025-07-14", "plan": "none", "price": 520.0, "customer_email": "grace.zielinski.472@example.test"}]}

## Turn 4: the model reads 2,946 tokens

- The model asks for `check_warranty({"serial": "TD45-22504"})`.
  - Your code runs it: `lab.agent.tools.check_warranty`.
  - The result goes back: {"serial": "TD45-22504", "product": "Tessa dishwasher", "bought_from": "Halvard Home order", "delivery_date": "2025-07-14", "plan": "none", "price": 520.0, "cover_ends": "2027-01-14", "in_cover_today": true, "days_since_delivery": 476, "days_out_of_cover": 0, "recalled": false, "today": "2026-11-02" ...

- The model asks for `read_past_cases({"customer_email": "grace.zielinski.472@example.test"})`.
  - Your code runs it: `lab.agent.tools.read_past_cases`.
  - The result goes back: {"cases": [{"case_ref": "PC-00186", "serial": "BK20-11867", "fault": "not_heating", "opened": "2026-05-14", "status": "closed", "outcome": "repair_booked", "goodwill_amount": null, "summary": "Reported not heating; a warranty repair was completed."}, {"case_ref": "PC-00428", "serial": "OH90-77478",  ...

## Turn 5: the model reads 3,296 tokens

- The model asks for `book_service_visit({"serial": "TD45-22504", "fault": "door_or_lid"})`.
  - Your code runs it: `lab.agent.tools.book_service_visit`.
  - The result goes back: {"visit_id": 1, "serial": "TD45-22504", "region": "Wales and West", "slot_id": "S-5-001", "starts": "2026-11-03T08:00:00"}

## Turn 6: the model reads 3,392 tokens

- The model asks for `close_case({"serial": "TD45-22504", "decision": "repair_booked", "reason": "in_cover", "reply": "Thanks for confirming the correct order number. Your Tessa dishwasher is in warranty cover, and I\u2019ve booked an engineer to repair the door/latch fault. The first available visit is 3 November 2026 at 08:00."})`.
  - Your code runs it: `lab.agent.tools.close_case`.
  - The result goes back: {"status": "closed", "serial": "TD45-22504", "open_appliances": []}

## Stopped: closed
