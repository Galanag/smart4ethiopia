from odoo import api, fields, models


class CalendarEvent(models.Model):
    _inherit = 'calendar.event'

    marketing_campaign_id = fields.Many2one(
        'bls.marketing.campaign',
        string='Marketing Campaign',
        ondelete='set null',
        index=True,
    )
    social_post_id = fields.Many2one(
        'bls.social.post',
        string='Social Post',
        ondelete='set null',
    )

    @api.onchange('social_post_id')
    def _onchange_social_post_id(self):
        if self.social_post_id and self.social_post_id.campaign_id:
            self.marketing_campaign_id = self.social_post_id.campaign_id

    @api.onchange('marketing_campaign_id')
    def _onchange_marketing_campaign_id(self):
        if self.social_post_id and self.marketing_campaign_id and self.social_post_id.campaign_id != self.marketing_campaign_id:
            self.social_post_id = False
