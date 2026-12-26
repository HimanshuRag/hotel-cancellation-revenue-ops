# As-Is and To-Be booking, verification, deposit and waitlist process

These maps are BPMN-style swimlanes written in Mermaid. They describe the operating process a revenue-operations team can review. They are not an export from a BPMN tool.

## As-Is

```mermaid
flowchart LR
    subgraph Guest
        G1[Search and book]
        G2[May cancel before arrival]
        G3[Arrive or no-show]
    end
    subgraph Channel
        C1[Direct, TA/TO, corporate or group booking enters PMS]
    end
    subgraph Reservations
        R1[Record booking, deposit type and lead time]
        R2[No standard pre-arrival confirmation]
        R3[Cancellation recorded when status changes]
    end
    subgraph RevenueOps
        V1[Inventory held until cancellation or arrival]
        V2[Late release is hard to resell]
    end
    subgraph Finance
        F1[Deposit type stored]
        F2[Non Refund cancellations not reconciled before reporting]
    end
    G1 --> C1 --> R1 --> V1
    G2 --> R3 --> V2
    R1 --> R2 --> G3
    R1 --> F1 --> F2
```

Observed operating gaps:

1. Long lead-time bookings can hold inventory for months and then cancel.
2. There is no timed confirmation step that converts a late cancellation into an earlier release.
3. Waitlist demand is not systematically matched to rooms released close to arrival.
4. Non Refund bookings show a cancellation rate that is inconsistent with a forfeited full-stay deposit, and the exception is not routed to PMS or Finance.

## To-Be

```mermaid
flowchart LR
    subgraph Guest
        G1[Book]
        G2[Confirm, amend or cancel at T-14]
        G3[Second confirmation at T-7 if still unconfirmed]
        G4[Arrive]
    end
    subgraph Reservations
        R1[Create booking and validate guest count and ADR]
        R2[Send T-14 confirmation to high-risk bookings]
        R3[Send T-7 reminder if no response]
        R4[Release room when guest cancels or fails confirmation rules]
    end
    subgraph RevenueOps
        V1[Score high-risk cohort]
        V2[Offer released room to waitlist]
        V3[Apply overbooking buffer only on constrained nights]
        V4[Log walks and relocation cost]
    end
    subgraph Finance
        F1[Reconcile Non Refund deposit against payment]
        F2[Hold policy change until anomaly is explained]
    end
    subgraph Audit
        A1[Store confirmation, release, backfill and exception events]
    end
    G1 --> R1 --> V1 --> R2 --> G2
    G2 -->|confirmed| G4
    G2 -->|no response| R3 --> G3
    G2 -->|canceled| R4 --> V2
    G3 -->|canceled or expired| R4
    V2 --> V3 --> V4
    R1 --> F1 --> F2
    R2 --> A1
    R4 --> A1
    V2 --> A1
    V4 --> A1
```

## Control points

| Step | Owner | Control |
|---|---|---|
| Booking validation | Reservations | Reject or quarantine zero-guest bookings and impossible ADR values |
| T-14 confirmation | Reservations | Target the high-risk cohort first: lead time over 90 days, no deposit, new guest, no booking changes, no special requests |
| T-7 reminder | Reservations | Only bookings still active and still unconfirmed |
| Waitlist backfill | Revenue operations | Offer released inventory before the arrival date, and record whether it was resold |
| Overbooking buffer | Revenue operations | Use a conservative buffer, and only on nights near the capacity proxy |
| Deposit reconciliation | Finance with PMS owner | Compare Non Refund flags with actual deposit collection before changing cancellation terms |
| Audit trail | Revenue operations | Keep timestamp, booking key, action, outcome and owner |
