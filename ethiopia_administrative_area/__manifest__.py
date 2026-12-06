{
    "name": "Ethiopia Administrative Areas",
    "summary": "Country-aware cascading Region, Zone, Woreda and Kebele fields",
    "description": """
        Manage Ethiopia's administrative hierarchy on Contacts and CRM Leads/Opportunities.

        The bundled Ethiopia_AdminBoundaries.csv file is imported automatically at installation.
        Users can select Country -> Region -> Zone -> Woreda -> Kebele. Internal users may
        create new administrative records directly from the relational dropdowns.
    """,
    "version": "19.0.3.0.0",
    "category": "Sales/CRM",
    "license": "LGPL-3",
    "depends": ["base", "crm"],
    "data": [
        "security/ir.model.access.csv",
        "wizard/administrative_area_import_views.xml",
        "views/administrative_area_views.xml",
        "views/res_partner_views.xml",
        "views/crm_lead_views.xml",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
    "application": True,
    "auto_install": False,
}
