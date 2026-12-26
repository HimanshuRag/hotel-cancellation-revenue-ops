# Stakeholder decision memo

**To:** Revenue Operations, City Hotel and Resort Hotel General Managers, Finance, PMS owner  
**From:** Business Analysis  
**Subject:** Cancellation revenue at risk, the Non Refund deposit anomaly, and a controlled two-property test

## Decision requested

Approve a phased test of pre-arrival confirmation and waitlist backfill, and a conservative overbooking buffer on constrained nights. Do **not** change Non Refund deposit policy until PMS and Finance explain why those bookings cancel at nearly 100%.

## Key findings

Cleaned bookings: **119,208** of **119,390** gross bookings. Cleaning removes **180** zero-guest bookings, **1** negative ADR booking and **1** booking with ADR above 1,000.

| Scope | Bookings | Cancellation rate | Revenue at risk | Realized revenue |
|---|---:|---:|---:|---:|
| Gross | 119,390 | 37.04% | 16,727,237.12 | 25,996,260.41 |
| Cleaned | 119,208 | 37.08% | 16,721,837.12 | 25,986,976.03 |

- City Hotel cancellation rate **41.79%**, revenue at risk **10,879,659.78**.
- Resort Hotel cancellation rate **27.77%**, revenue at risk **5,842,177.34**.
- Online TA is **61.16%** of cleaned revenue at risk (10,227,646.11).
- Groups cancel at **61.11%**. Direct bookings cancel at **15.37%**.
- Cancellation rises with lead time. At 366+ days, City Hotel is **71.11%** and Resort Hotel is **46.62%**.
- Repeat guests cancel at **14.65%**, new guests at **37.81%**.
- Bookings with a prior cancellation cancel at **91.68%**, against **33.94%** with no prior cancellation.
- One booking change: cancellation rate **14.24%**, against **40.87%** with no changes.
- One special request: cancellation rate **22.05%**, against **47.77%** with none.
- High-risk cohort (lead time > 90, no deposit, new guest, no changes, no special requests): **16,597** bookings, **13.92%** of cleaned bookings, cancellation rate **49.59%**, revenue at risk **3,686,790.10**. Other cleaned bookings cancel at **35.05%**.

Proxy RevPAR, using the capacity proxy, is **80.08** at the City Hotel and **77.71** at the Resort Hotel. Net realized ADR is **106.98** and **96.83**.

## Data-quality note: Non Refund deposits

On the gross extract, Non Refund bookings number **14,587** and cancel at **99.36%**. No Deposit bookings cancel at **28.38%**, and Refundable bookings cancel at **22.22%**.

The data dictionary defines Non Refund as a deposit equal to the total stay cost. A cancellation rate near 100% is inconsistent with a deposit that the guest would forfeit. The concentration is in group and offline agency business. City Hotel Groups via TA/TO account for **7,504** Non Refund bookings, with a cancellation rate of **100.00%**.

This is a flag, not a root cause. Possible explanations to test with the PMS owner and Finance include a deposit flag written at cancellation, group blocks cancelled and rebooked, or deposits that were not collected. A BA should not recommend stricter deposit enforcement from this field until that reconciliation is done.

Other audit counts on the gross extract: missing company **112,593** (94.31%), missing agent **16,340**, missing country **488**, extra duplicate-like rows **31,994**. Duplicate-like rows are not deleted because the extract has no booking identifier.

## Policy scenarios

### Overbooking buffer

The model reconstructs rooms on the books 7 days before each stay night and evaluates a buffer only on nights at or above 95% of the capacity proxy. Capacity proxy: City Hotel **226** rooms, Resort Hotel **187** rooms.

| Scenario | Room nights filled | Walk room nights | Revenue protected | Walk cost | Net protected revenue |
|---|---:|---:|---:|---:|---:|
| 50% buffer, walk cost 1.0x ADR | 1,645.76 | 277.22 | 196,567.93 | 33,551.45 | 163,016.48 |
| 50% buffer, walk cost 3.0x ADR | 1,645.76 | 277.22 | 196,567.93 | 100,654.36 | 95,913.57 |
| Best net in the grid: 100% buffer, walk cost 0.5x ADR | 2,514.47 | 1,331.50 | 299,516.74 | 80,361.02 | 219,155.72 |

The highest net in the grid is **219,155.72**, but it assumes a low walk cost and produces **1,331.50** walk room nights, with a walk rate of **31.00%** of extra bookings accepted. The 50% buffer remains positive at a 3.0x walk cost, so it is the more robust starting point.

### Pre-arrival confirmation

At T-14, **58,596** cleaned bookings are still active, and **6,062** of them later cancel or no-show, with listed revenue **2,183,331.17**. At T-7, **62,427** are still active and **4,010** later cancel or no-show, with listed revenue **1,392,555.79**.

If 25% of that later-cancel revenue is released early and 50% of the released value is resold, and each contacted booking costs **1.50**:

| Horizon | Bookings contacted | Revenue recovered | Contact cost | Net protected revenue |
|---|---:|---:|---:|---:|
| T-14 | 58,596 | 272,916.40 | 87,894.00 | 185,022.40 |
| T-7 | 62,427 | 174,069.47 | 93,640.50 | 80,428.97 |

Contacting every active booking is expensive. The operating recommendation is to start with the high-risk cohort rather than the full active book.

## Recommendations

1. Ask PMS and Finance to reconcile Non Refund cancellations against deposit collection before any deposit-policy change.
2. Pilot T-14 and T-7 confirmation on the high-risk cohort, with no automatic cancellation for non-response.
3. Backfill released rooms from the waitlist and record resale success.
4. Test a 50% overbooking buffer only on nights near the capacity proxy, and track walks.
5. Keep duplicate-like rows in reporting until a booking identifier is available.

## Phased two-property rollout

| Phase | Scope | Exit criterion |
|---|---|---|
| 0. Data reconciliation | Both properties, Non Refund exception list | Finance and PMS owner classify the anomaly |
| 1. City Hotel pilot | High-risk cohort, T-14 / T-7 confirmation and waitlist backfill | Confirmation outcomes and resale are logged for a full arrival month |
| 2. Resort Hotel pilot | Same process, separate baseline because cancellation behaviour differs | Same logging standard, no uncontrolled auto-cancel |
| 3. Controlled overbooking | Constrained nights only, 50% buffer | Walks and relocation cost recorded against the scenario |
| 4. Review | Both General Managers | Decide whether to extend, narrow or stop |

## UAT acceptance criteria

1. Gross and cleaned booking counts reconcile to the audit tables.
2. Zero-guest bookings and ADR outliers are excluded from cleaned KPIs and listed in the audit.
3. Non Refund cancellations appear on the Finance exception list when no matching deposit is found.
4. A high-risk booking receives one T-14 confirmation, and a confirmed booking does not receive the T-7 reminder.
5. Non-response creates a manual task and does not cancel the booking.
6. A released room creates a waitlist offer and an audit record.
7. Overbooking is not applied on nights below 95% of the capacity proxy.
8. Dashboard scenario pages label walk-cost multipliers, resale rates and the capacity proxy as assumptions.
