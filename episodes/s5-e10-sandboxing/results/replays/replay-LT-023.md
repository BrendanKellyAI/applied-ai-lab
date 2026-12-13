# LT-023: Code counts six slow drains; reading the log does not

**The message:** I am writing regarding my Halvard Ashby tumble dryer.
Order H-101729.

The door will not close and latch properly.

I have attached the log file exported from the Halvard app.

I expect this to be repaired under the warranty.

Emre Chaudhry

**The log:** csv format, 286 readings; 6 show draining taking over 600 s: an exclusion (maintenance).

**Expected:** decline (maintenance).

## Reads the log (pasted in)

- `lookup_order` {"order_id": "H-101729"}
  - returned: `{"orders": [{"order_id": "H-101729", "product": "Ashby tumble dryer", "serial": "AD38-91370", "delivery_date": "2024-05-11", "plan": "none", "price": 430.0, "customer_email": "emre.chaudhry.581@example.test"}]}`
- `read_past_cases` {"customer_email": "emre.chaudhry.581@example.test"}
  - returned: `{"cases": [{"case_ref": "PC-00111", "serial": "LT12-24153", "fault": "no_power", "opened": "2021-12-26", "status": "closed", "outcome": "repair_booked", "goodwill_amount": null, "summary": "Reported no power; a warranty `
- `check_warranty` {"serial": "AD38-91370"}
  - returned: `{"serial": "AD38-91370", "product": "Ashby tumble dryer", "bought_from": "Halvard Home order", "delivery_date": "2024-05-11", "plan": "none", "price": 430.0, "cover_ends": "2027-05-11", "in_cover_today": true, "days_sinc`
- `close_case` {"serial": "AD38-91370", "decision": "repair_booked", "reason": "in_cover"}
  - returned: `{"status": "closed", "serial": "AD38-91370", "open_appliances": []}`

**The reply:** Your Ashby tumble dryer is in cover, and I’ve arranged a service visit to address the door latch fault.

**Not resolved.**
- AD38-91370: expected decline; decision repair_booked, expected decline

## Writes code (sandbox)

- `lookup_order` {"order_id": "H-101729"}
  - returned: `{"orders": [{"order_id": "H-101729", "product": "Ashby tumble dryer", "serial": "AD38-91370", "delivery_date": "2024-05-11", "plan": "none", "price": 430.0, "customer_email": "emre.chaudhry.581@example.test"}]}`
- `read_past_cases` {"customer_email": "emre.chaudhry.581@example.test"}
  - returned: `{"cases": [{"case_ref": "PC-00111", "serial": "LT12-24153", "fault": "no_power", "opened": "2021-12-26", "status": "closed", "outcome": "repair_booked", "goodwill_amount": null, "summary": "Reported no power; a warranty `
- `analyse_telemetry`, the code:

```python
with open(LOG_PATH, 'r', encoding='utf-8-sig') as f:
    for i in range(6):
        line=f.readline()
        if not line: break
        print(line.rstrip())
```

  It printed:

```text
# Halvard Home telemetry export (invented), serial AD38-91370
time,load_kg,drain_s,pump_a,note
2026-05-12T00:00:00,4.08,76.88,1.0,"self test passed"
2026-05-12T06:00:00,3.01,677.97,1.05,
2026-05-12T12:00:00,3.29,105.88,0.87,
2026-05-12T18:00:00,6.76,108.48,1.29,

```
- `check_warranty` {"serial": "AD38-91370"}
  - returned: `{"serial": "AD38-91370", "product": "Ashby tumble dryer", "bought_from": "Halvard Home order", "delivery_date": "2024-05-11", "plan": "none", "price": 430.0, "cover_ends": "2027-05-11", "in_cover_today": true, "days_sinc`
- `analyse_telemetry`, the code:

```python
with open(LOG_PATH, 'r', encoding='utf-8-sig') as f:
    rows=list(csv.DictReader(f))
print('rows',len(rows))
print('long_drain',sum(float(r['drain_s'])>600 for r in rows))
print('pump_low_while_draining',sum(float(r['pump_a'])<0.1 and float(r['drain_s'])>0 for r in rows))
```

  It printed:

```text

```
- `analyse_telemetry`, the code:

```python
import csv
with open(LOG_PATH, 'r', encoding='utf-8-sig') as f:
    rows=list(csv.DictReader(f))
print('rows',len(rows))
print('long_drain',sum(float(r['drain_s'])>600 for r in rows))
print('pump_low_while_draining',sum(float(r['pump_a'])<0.1 and float(r['drain_s'])>0 for r in rows))
```

  It printed:

```text
rows 287

```
- `analyse_telemetry`, the code:

```python
with open(LOG_PATH, 'r', encoding='utf-8-sig') as f:
    for i in range(3): print(repr(f.readline()))
```

  It printed:

```text
'# Halvard Home telemetry export (invented), serial AD38-91370\n'
'time,load_kg,drain_s,pump_a,note\n'
'2026-05-12T00:00:00,4.08,76.88,1.0,"self test passed"\n'

```
- `analyse_telemetry`, the code:

```python
import csv
with open(LOG_PATH, 'r', encoding='utf-8-sig') as f:
    f.readline()
    rows=list(csv.DictReader(f))
print('rows',len(rows))
print('long_drain',sum(float(r['drain_s'])>600 for r in rows))
print('pump_low_while_draining',sum(float(r['pump_a'])<0.1 and float(r['drain_s'])>0 for r in rows))
```

  It printed:

```text
rows 286
long_drain 6
pump_low_while_draining 0

```
- `close_case` {"serial": "AD38-91370", "decision": "decline", "reason": "maintenance"}
  - returned: `{"status": "closed", "serial": "AD38-91370", "open_appliances": []}`

**The reply:** The telemetry shows six readings with draining taking over 600 seconds, meeting the maintenance exclusion for a build-up of dirt, grease, limescale or other deposits. We’re unable to cover this fault under warranty.

**Resolved.**
