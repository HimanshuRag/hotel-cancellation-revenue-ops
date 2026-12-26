# Power Automate workflow specification

Cloud-flow design for pre-arrival confirmation, deposit reconciliation and waitlist backfill. This is a specification for build and UAT. It is not a deployed flow.

## Flow 1: T-14 pre-arrival confirmation

| Item | Specification |
|---|---|
| Trigger | Scheduled cloud flow, daily at 08:00 property local time |
| Source | PMS booking view or a SharePoint / Dataverse extract refreshed overnight |
| Filter | Arrival date = today + 14 days; booking still active; high-risk cohort first |
| High-risk rule | Lead time > 90, deposit type = No Deposit, not a repeated guest, booking changes = 0, special requests = 0 |
| Action | Send confirmation email or SMS with confirm, amend and cancel links |
| Response window | 72 hours |
| If confirmed | Write status = Confirmed, timestamp, channel |
| If canceled | Write status = Released, notify waitlist flow |
| If no response | Queue for Flow 2 |
| Exception | Missing email and phone: create a reservations task, do not auto-cancel |

## Flow 2: T-7 reminder

| Item | Specification |
|---|---|
| Trigger | Scheduled daily at 08:00 |
| Filter | Arrival date = today + 7 days; still active; T-14 response missing or unconfirmed |
| Action | Send one reminder |
| Response window | 48 hours |
| If still no response | Do not auto-cancel. Create a manual review task for reservations, because a non-response is not proof of cancellation |
| Output | Confirmation outcome stored for the audit trail |

## Flow 3: Non Refund deposit reconciliation alert

| Item | Specification |
|---|---|
| Trigger | Scheduled daily, after the PMS and payment extracts land |
| Filter | deposit_type = Non Refund and reservation_status in (Canceled, No-Show) |
| Check | Match booking to payment / deposit ledger |
| Alert | If no matching deposit, or deposit refunded, add the booking to a Finance exception list |
| Recipients | PMS owner and Finance controller |
| Rule | Do not change deposit policy from the dashboard until this exception list is explained |

## Flow 4: Waitlist backfill

| Item | Specification |
|---|---|
| Trigger | When a booking is released by cancellation or by an approved confirmation outcome |
| Filter | Same hotel, overlapping stay dates, waitlist status = Open |
| Action | Offer the room to the next eligible waitlist booking |
| Timeout | 12 hours, then offer the next booking |
| Success | Record resold = Yes, resale revenue, and time from release to resale |
| Failure | Record resold = No and reason |

## Exception handling and audit trail

| Exception | Handling |
|---|---|
| PMS extract late | Stop the flow, notify revenue operations, retry once after 2 hours |
| Duplicate booking keys | Quarantine and do not send duplicate guest messages |
| Guest contact invalid | Manual task, no automatic cancellation |
| Payment file missing | Deposit alert marked Incomplete, not Cleared |
| Walk or relocation | Manual entry by front office, linked to the stay night |

Audit columns: run ID, booking key, hotel, arrival date, flow name, action, outcome, timestamp, owner, exception reason.

## Acceptance checks for the flow

1. A high-risk booking arriving in 14 days receives exactly one T-14 message.
2. A confirmed booking does not receive the T-7 reminder.
3. A Non Refund cancellation without a matching deposit appears on the Finance exception list.
4. A released room creates a waitlist offer and an audit row.
5. A missing contact does not cancel the booking.
