{
    'name': 'BLS Referral & Affiliate Management',
    'version': '19.0.1.0.0',
    'category': 'Sales',
    'summary': 'Referral lifecycle and payment-driven affiliate commissions',
    'description': '''Reusable referral and affiliate management for Odoo 19 Community.
Tracks Affiliate -> Referral -> CRM -> Sale -> Invoice/Payment -> Commission approval -> Affiliate payment.
The module orchestrates standard Odoo CRM, Sales, Contacts and Accounting.''',
    'author': 'BLS',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'crm', 'sale_management', 'account', 'contacts'],
    'data': [
        'security/referral_security.xml',
        'security/ir.model.access.csv',
        'data/referral_data.xml',
        'views/res_partner_views.xml',
        'views/referral_service_views.xml',
        'views/referral_commission_rule_views.xml',
        'views/referral_views.xml',
        'views/referral_commission_views.xml',
        'views/crm_lead_views.xml',
        'views/sale_order_views.xml',
        'views/account_move_views.xml',
        'views/menu_items.xml',
    ],
    'installable': True,
    'application': True,
}
