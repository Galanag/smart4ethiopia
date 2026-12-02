from odoo import fields, models


class BlsEventType(models.Model):
    _name = "bls.event.type"
    _description = "Event Type"
    _order = "sequence, name"

    name = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    active = fields.Boolean(default=True)
    description = fields.Text()

    _constraints = [
        models.Constraint(
            'unique(name, company_id)',
            'Event type name must be unique per company.',
        ),
    ]
