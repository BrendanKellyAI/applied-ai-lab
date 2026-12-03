# A second client: `lab agent mcp-serve`, case D-001

## halvard-records

| Tool | Read only | Destructive |
|---|---|---|
| `lookup_order` | True | False |
| `check_warranty` | True | False |
| `search_knowledge_base` | True | False |
| `read_past_cases` | True | False |
| `ask_customer` | True | False |

`lookup_order` with an empty product:

```json
{
 "error": "give an order_id or a customer_email"
}
```

## halvard-actions

| Tool | Read only | Destructive |
|---|---|---|
| `book_service_visit` | False | True |
| `issue_refund` | False | True |
| `request_approval` | False | True |
| `close_case` | False | True |

`lookup_order` asked of the actions server:

```json
{"error": "there is no tool called lookup_order"}
```
