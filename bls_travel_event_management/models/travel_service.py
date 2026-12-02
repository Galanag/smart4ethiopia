from odoo import api, fields, models


class BlsTravelService(models.Model):
    _name = "bls.travel.service"
    _description = "Travel Service"
    _order = "sequence, name"

    name = fields.Char(required=True, index=True)
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    product_id = fields.Many2one(
        "product.product",
        string="Sales Product",
        domain="[('sale_ok', '=', True), '|', ('company_id', '=', False), ('company_id', '=', company_id)]",
        help="Optional product used when a quotation is created from a travel request.",
    )
    active = fields.Boolean(default=True)
    description = fields.Text()

    _constraints = [
        models.Constraint(
            'unique(name, company_id)',
            'Travel service name must be unique per company.',
        ),
    ]

    @api.onchange("company_id")
    def _onchange_company_id(self):
        if self.product_id and self.product_id.company_id and self.product_id.company_id != self.company_id:
            self.product_id = False
