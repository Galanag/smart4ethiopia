{
    "name": "BLS Travel & Event Management",
    "version": "19.0.1.0.0",
    "category": "Services/Travel & Events",
    "summary": "Travel requests, itineraries, events and operational scheduling",
    "description": '''
BLS Travel & Event Management
==============================
A reusable operational layer for travel services and event/program management.

The module orchestrates standard Odoo CRM, Sales, Project, Calendar, Contacts,
Accounting and Chatter. It does not replace those applications.

V1 deliberately excludes airline/GDS/flight/hotel booking engines, portals,
ticket issuance, visa automation, supplier booking and payment gateways.
''',
    "author": "BLS",
    "license": "LGPL-3",
    "depends": [
        "base",
        "mail",
        "contacts",
        "crm",
        "sale_management",
        "account",
        "project",
        "calendar",
    ],
    "data": [
        "security/travel_event_security.xml",
        "security/ir.model.access.csv",
        "data/travel_event_data.xml",
        "views/travel_service_views.xml",
        "views/travel_itinerary_views.xml",
        "views/travel_request_views.xml",
        "views/event_type_views.xml",
        "views/event_schedule_views.xml",
        "views/event_views.xml",
        "views/crm_lead_views.xml",
        "views/sale_order_views.xml",
        "views/account_move_views.xml",
        "views/menu_items.xml",
    ],
    "installable": True,
    "application": True,
}
