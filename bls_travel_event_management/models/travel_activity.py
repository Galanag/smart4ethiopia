from odoo import api, fields, models


class BlsTravelActivity(models.Model):
    _name = "bls.travel.activity"
    _description = "Travel Activity"
    _order = "name"

    name = fields.Char(required=True)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    active = fields.Boolean(default=True)

    _constraints = [
        models.Constraint(
            "unique(name, company_id)",
            "Travel activity name must be unique per company.",
        ),
    ]
