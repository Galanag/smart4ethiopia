from odoo import api, fields, models, _


class BlsReferralService(models.Model):
    _name = 'bls.referral.service'
    _description = 'Referral Service'
    _order = 'name'
    _check_company_auto = True

    name = fields.Char(string='Service Name', required=True)
    company_id = fields.Many2one('res.company', string='Company', required=True,
                                 default=lambda self: self.env.company, index=True)
    product_id = fields.Many2one('product.product', string='Sales Product',
                                 domain="[('sale_ok', '=', True)]", check_company=True)
    team_id = fields.Many2one('crm.team', string='Sales Team', check_company=True)
    default_commission_rule_id = fields.Many2one(
        'bls.referral.commission.rule', string='Default Commission Rule', check_company=True,
        domain="[('active', '=', True), ('company_id', '=', company_id), ('referral_service_id', '=', id)]"
    )
    active = fields.Boolean(default=True)

    # SQL constraints replaced with models.Constraint in Odoo 19
    _constraints = [
        models.Constraint(
            'unique(name, company_id)',
            'Referral service must be unique per company.',
        ),
    ]

    @api.onchange('company_id')
    def _onchange_company_id(self):
        self.product_id = False
        self.team_id = False
        self.default_commission_rule_id = False
