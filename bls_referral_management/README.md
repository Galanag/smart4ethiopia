# BLS Referral & Affiliate Management — Odoo 19 Community

## Workflow

Affiliate Registration → Referral Submitted → CRM Lead/Opportunity → Follow-Up → Customer Conversion → Customer Payment → Commission Approval → Affiliate Payment.

## Design

This module extends standard Odoo Contacts, CRM, Sales and Accounting. It does not create a second sales pipeline, invoice ledger, payment gateway, affiliate portal, or wallet.

## Important payment behavior

A commission is created as **Pending** when a referred customer invoice is posted and a valid commission rule is available. It becomes **Eligible only after actual customer payment/reconciliation is detected**. A CRM Won opportunity alone never makes a commission payable.

Partial customer payments update the customer-paid amount and make the commission eligible once payment is received. Commission amount for percentage rules is calculated from the paid amount in company currency. Fixed rules use the configured fixed company-currency amount.

## Duplicate protection

A SQL uniqueness constraint prevents more than one commission for the same referral and invoice.

## Installation

1. Copy `bls_referral_management` into an Odoo 19 addons path.
2. Restart Odoo.
3. Update Apps List.
4. Install **BLS Referral & Affiliate Management**.
5. Assign Referral User/Manager/Administrator groups.
6. Configure Referral Services and Commission Rules before processing referred sales.

## Suggested test sequence

1. Create an affiliate contact and give it a unique referral code.
2. Configure a Referral Service.
3. Configure a percentage or fixed Commission Rule.
4. Create a Referral.
5. Create the CRM lead from the Referral.
6. Create a quotation from the referred opportunity.
7. Confirm the sale and create/post the customer invoice.
8. Verify the Commission is Pending.
9. Register and reconcile a customer payment.
10. Verify the Commission becomes Eligible and the paid amount is updated.
11. Manager approves it.
12. Enter the external/manual affiliate payment reference.
13. Mark it Paid.

## V1 exclusions

No public affiliate portal, self-registration website, referral URLs/cookies, marketing attribution cookies, automatic bank payment, multi-level commissions, tiered/network marketing, affiliate wallet, or external payment gateway integration.
