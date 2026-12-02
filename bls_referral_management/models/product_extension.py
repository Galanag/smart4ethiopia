from odoo import api, fields, models


class ProductProduct(models.Model):
    _inherit = 'product.product'

    is_referral_service = fields.Boolean(string='Referral Service', tracking=True)
    default_commission_rule_id = fields.Many2one(
        'bls.referral.commission.rule',
        string='Default Commission Rule',
        tracking=True,
    )
    is_travel_service = fields.Boolean(string='Travel Service', tracking=True)

    @api.onchange('is_referral_service')
    def _onchange_is_referral_service(self):
        if self.is_referral_service and self.type != 'service':
            self.type = 'service'

    @api.onchange('is_travel_service')
    def _onchange_is_travel_service(self):
        if self.is_travel_service and self.type != 'service':
            self.type = 'service'
