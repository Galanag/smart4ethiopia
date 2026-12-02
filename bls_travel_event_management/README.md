# BLS Travel & Event Management — Odoo 19

Module: `bls_travel_event_management`

## Scope

This module implements the Travel Service Management and Event/Program Management
requirements as an orchestration layer around standard Odoo:

- Contacts
- CRM
- Sales
- Accounting
- Project
- Calendar
- Chatter / Activities

It intentionally does not implement airline/GDS/flight/hotel booking engines,
external reservation portals, ticket issuance, visa automation, supplier booking,
or payment gateways.

## Main models

- `bls.travel.request`
- `bls.travel.service`
- `bls.travel.itinerary`
- `bls.event`
- `bls.event.type`
- `bls.event.schedule`

## Important implementation choices

### Sales

Quotations are standard `sale.order` records. Travel/Event records only keep
the relationship and optionally add a configured travel-service product to a
travel quotation.

### Accounting

Invoices remain standard `account.move` records. Payment status is derived
from the linked invoice(s); no custom financial ledger is created.

### Calendar

Itinerary and event schedule records can create standard `calendar.event`
records. Existing Calendar functionality is not duplicated.

### Project

A confirmed event can create a standard `project.project`. Standard project
tasks remain the source of truth for task management.

### Documents

The module provides a generic `ir.attachment` bridge so it can run without
assuming the internal model of a separate `bls_document_management` module.
If that module exposes a specific document model, a small adapter can be added
without changing the travel/event workflow.

## Installation

1. Copy the `bls_travel_event_management` folder into a custom addons path.
2. Ensure dependencies are installed.
3. Restart Odoo.
4. Update Apps list.
5. Install **BLS Travel & Event Management**.
6. Assign users to Travel/Event User, Manager, or Administrator.

## Recommended test flow

### Travel

CRM Opportunity -> Create Travel Request -> Confirm Requirements ->
Create Quotation -> Confirm Travel -> add itinerary -> Schedule ->
Create Calendar Events -> Start Service -> Complete -> invoice/payment
from standard Odoo Accounting.

### Event

CRM Opportunity -> Create Event -> Create Quotation -> Confirm ->
Create Project -> Planning/Promotion -> add schedule -> Create Calendar Events ->
Execution -> Completion -> standard invoice/payment.

## Note

The module has been generated from the supplied Smart4 requirements and the
previous implementation guide. It should be installed and tested against the
exact Odoo 19 Community build used by the client, especially inherited view
XML anchors and any existing custom `bls_document_management` model.
