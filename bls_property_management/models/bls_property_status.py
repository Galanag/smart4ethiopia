from odoo import models, fields

class BlsPropertyStatus(models.Model):
    _name = 'bls.property.status'
    _description = 'Property Status'
    _order = 'sequence, id'

    name = fields.Char('Status Name', required=True, translate=True)
    sequence = fields.Integer('Sequence', default=10)
    code = fields.Char('Internal Code', help='Used for system logic (e.g. available, sold)')
    active = fields.Boolean(default=True)
