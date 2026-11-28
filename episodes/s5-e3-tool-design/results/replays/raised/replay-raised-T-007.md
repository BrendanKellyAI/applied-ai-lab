# Case T-007, arm raised


## Turn 1: 2,435 tokens in, 78 out

- Calls lookup_order(order_id='H-101505')
  - Result: {"orders": [{"order_id": "H-101505", "product": "Lumen smart thermostat", "serial": "LT12-80549", "delivery_date": "2024-06-10", "plan": "none", "price": 180.0, "customer_email": "emre.baptiste.108@example.test"}]}
- Calls check_warranty(serial='unknown') (error)
  - Result: {"error": "no appliance with serial unknown", "hint": "check the serial on the rating plate"}

## Stopped: crash
