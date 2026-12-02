from odoo import models, fields

class BlsPropertyType(models.Model):
    _name = 'bls.property.type'
    _description = 'Property Type'

    name = fields.Char('Type Name', required=True)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company)
