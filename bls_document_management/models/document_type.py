from odoo import models, fields

class DocumentType(models.Model):
    _name = 'bls.document.type'
    _description = 'Document Type'
    
    name = fields.Char(string='Name', required=True)
    code = fields.Char(string='Code')
    description = fields.Text(string='Description')
    active = fields.Boolean(default=True)
