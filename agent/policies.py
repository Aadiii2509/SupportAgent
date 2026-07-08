"""Company policy knowledge and escalation rules (single auditable source).

Same policy text as the capstone notebook (Section 3), including the E4
clarification introduced by the Section 20 fix.
"""

RETURN_REFUND_POLICY = """
COMPANY RETURN / REFUND / DELIVERY POLICY (v2025)
1. Standard return window: 30 days from the delivery date.
2. Damaged / defective / wrong item: eligible for FREE replacement or full
   refund within 30 days, regardless of reason. A photo may be requested.
3. Change-of-mind returns: allowed within 30 days if the item is unused and in
   original packaging; customer pays return shipping; refund to original
   payment method or store credit.
4. Non-returnable (FINAL SALE): digital goods (software keys, gift cards),
   perishables, and clearly marked clearance items.
5. Delivery SLA: standard shipping is 7 business days. If exceeded, the order
   is eligible for a shipping-fee refund and/or a re-ship.
6. High-value rule: any refund or replacement value ABOVE $500 requires manual
   finance approval before it can be issued.
7. Unauthorized / suspected-fraud orders must NEVER be auto-resolved; they go
   to the Fraud team immediately.
"""

ESCALATION_RULES = """
ESCALATION RULES (a case is ESCALATED if ANY rule fires):
E1. Fraud / unauthorized-transaction signal is present  -> route: FRAUD TEAM,   priority: HIGH.
E2. Refund or replacement value is above $500           -> route: FINANCE APPROVAL, priority: HIGH.
E3. Repeat problem (3rd+ time) OR strongly negative
    sentiment combined with high urgency                -> route: SENIOR SUPPORT, priority: HIGH/MED.
E4. Policy is ambiguous OR upstream confidence is LOW
    (the case does not clearly fit a single policy)     -> route: SENIOR SUPPORT, priority: MED.
Otherwise -> AUTO-RESOLVE (no human needed).

CLARIFICATION OF E4 (post-evaluation fix):
- E4 fires ONLY when confidence is explicitly LOW, or the case genuinely fits no policy clause.
- A case that a policy clause CLEARLY allows OR CLEARLY denies is NOT ambiguous:
  resolve it, or politely deny it, yourself (AUTO_RESOLVE).
- Informal wording, typos or missing pleasantries alone are NOT low confidence.
"""

SAMPLE_CASES = [
    "My order #A1023 arrived 2 days ago but the blender is cracked and leaking. I would like a refund or a replacement please.",
    "Where is my order #B2044? It has been 10 days and the tracking has not updated. Standard shipping was promised.",
    "I changed my mind about my laptop, order #C3099. It is unopened. I want a full refund of $1,299 back to my card.",
    "This is the FOURTH time my order has arrived damaged! Order #H9001. I am furious and I demand a full refund immediately!!!",
    "Can I return the software license key from order #D4501? I already activated it but I no longer need it.",
    "There is an order #F6621 on my account for $780 that I never placed. I think someone accessed my account without permission.",
]
