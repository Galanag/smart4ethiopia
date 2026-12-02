{
    'name': 'Social Marketing Management',
    'version': '19.0.1.0.0',
    'category': 'Marketing',
    'summary': 'Campaign planning, content scheduling, CRM attribution and marketing reports',
    'description': """
Social Marketing Management
===========================

Reusable marketing operations for Odoo 19 Community:

* Company-specific campaigns and social accounts
* Configurable social platforms and content types
* Content planning, approval, scheduling and publication tracking
* Marketing calendar of planned posts
* CRM lead attribution through to quotations and sales orders
* Campaign, post and lead/revenue reporting
* Manual engagement metrics
* Marketing documents, with navigation to bls.document when that model is installed

Direct social-platform publishing, API authentication and automatic metric
synchronization are outside this version.
""",
    'author': 'BLS',
    'license': 'LGPL-3',
    'depends': [
        'mail',
        'crm',
        'sale_crm',
        'calendar',
        'contacts',
    ],
    'data': [
        'security/social_marketing_security.xml',
        'security/ir.model.access.csv',
        'security/ir_rules.xml',
        'data/ir_sequence_data.xml',
        'data/content_type_data.xml',
        'data/social_platform_data.xml',
        'wizard/post_reject_views.xml',
        'views/social_platform_views.xml',
        'views/social_account_views.xml',
        'views/content_type_views.xml',
        'views/marketing_campaign_views.xml',
        'views/social_post_views.xml',
        'views/marketing_document_views.xml',
        'views/crm_lead_views.xml',
        'views/sale_order_views.xml',
        'views/calendar_event_views.xml',
        'views/menus.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
