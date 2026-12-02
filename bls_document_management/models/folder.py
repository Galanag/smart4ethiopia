from odoo import models, fields


class DocumentFolder(models.Model):
    _name = 'bls.document.folder'
    _description = 'Document Folder'
    _order = 'sequence, name'

    name = fields.Char(string='Name', required=True)
    parent_id = fields.Many2one('bls.document.folder', string='Parent Folder', index=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    sequence = fields.Integer(string='Sequence', default=10)

    visibility = fields.Selection([
        ('public', 'All internal users'),
        ('private', 'Invited internal users (private)')
    ], string='Visibility', default='public', required=True)
    member_ids = fields.Many2many('res.users', string='Members')
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)

    _name_parent_uniq = models.Constraint(
        'unique(name, parent_id)',
        'A folder with the same name already exists in this parent folder.',
    )
