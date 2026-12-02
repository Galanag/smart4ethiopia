{
    'name': 'General Document Management',
    'version': '19.0.1.0',
    'category': 'Document Management',
    'summary': 'Upload, organize, and manage organizational documents.',
    'description': """
        A generic and configurable Document Management module.
        Features include:
        - Document creation with attachments
        - Folders and workspaces
        - Document Types and Tags
        - Expiry tracking and statuses
        - Linking documents to Odoo records
        - Multi-company support and access control
    """,
    'author': 'Your Company',
    'website': '',
    'depends': ['base', 'mail'],
    'data': [
        'security/security_groups.xml',
        'security/ir.model.access.csv',
        'security/security_rules.xml',
        'data/cron_views.xml',
        'views/folder_views.xml',
        'views/document_type_views.xml',
        'views/tag_views.xml',
        'views/document_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
