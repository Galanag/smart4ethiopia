from odoo import models, fields

class DocumentTag(models.Model):
    _name = 'bls.document.tag'
    _description = 'Document Tag'

    name = fields.Char(string='Name', required=True)
    color = fields.Integer(string='Color Index')
    active = fields.Boolean(default=True)
