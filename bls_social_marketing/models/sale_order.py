from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    marketing_campaign_id = fields.Many2one(
        related='opportunity_id.marketing_campaign_id',
        string='Marketing Campaign',
        store=True,
        index=True,
        readonly=True,
    )
    social_platform_id = fields.Many2one(
        related='opportunity_id.social_platform_id',
        string='Social Platform',
        store=True,
        readonly=True,
    )
    social_account_id = fields.Many2one(
        related='opportunity_id.social_account_id',
        string='Social Account',
        store=True,
        readonly=True,
    )
    social_post_id = fields.Many2one(
        related='opportunity_id.social_post_id',
        string='Social Post',
        store=True,
        readonly=True,
    )
