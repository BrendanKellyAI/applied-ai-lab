# Case T-001, arm pipeline


## Turn 1: 969 tokens in, 29 out

- Model: {"route":"warranty_claim","safety":false,"product":"Tessa dishwasher","fault":"door_or_lid"}

## Turn 2: 57 tokens in, 68 out

- Model: Thank you for getting in touch. We don’t yet have all the facts needed to resolve this, so we’re escalating your case to our specialist team for further review. They’ll look into it and contact you with an update on the next steps. We appreciate your patience.

Kind regards,  
Ha ...
- Calls lookup_order(order_id='H-101510')
  - Result: {"orders": [{"order_id": "H-101510", "product": "Fenwick cooker hood", "serial": "FH26-79587", "delivery_date": "2022-09-27", "plan": "none", "price": 310.0, "customer_email": "jonas.xu.189@example.test"}]}

## Stopped: closed
