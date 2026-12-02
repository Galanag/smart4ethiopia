from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class CrmLead(models.Model):
    _inherit = 'crm.lead'

    marketing_campaign_id = fields.Many2one(
        'bls.marketing.campaign',
        string='Marketing Campaign',
        check_company=True,
        tracking=True,
        index=True,
        ondelete='set null',
    )
    social_platform_id = fields.Many2one(
        'bls.social.platform',
        string='Social Platform',
        tracking=True,
        index=True,
        ondelete='set null',
    )
    social_account_id = fields.Many2one(
        'bls.social.account',
        string='Social Account',
        check_company=True,
        tracking=True,
        ondelete='set null',
    )
    social_post_id = fields.Many2one(
        'bls.social.post',
        string='Social Post',
        check_company=True,
        tracking=True,
        index=True,
        ondelete='set null',
    )
    marketing_currency_id = fields.Many2one(
        'res.currency',
        string='Marketing Currency',
        compute='_compute_marketing_revenue',
        store=True,
    )
    marketing_revenue = fields.Monetary(
        string='Attributed Revenue',
        currency_field='marketing_currency_id',
        compute='_compute_marketing_revenue',
        store=True,
        help='Untaxed total of confirmed sales orders linked to this lead.',
    )

    @api.depends(
        'company_id',
        'order_ids.state',
        'order_ids.amount_untaxed',
        'order_ids.currency_id',
        'order_ids.date_order',
        'order_ids.company_id',
    )
    def _compute_marketing_revenue(self):
        for lead in self:
            currency = lead.company_id.currency_id or self.env.company.currency_id
            lead.marketing_currency_id = currency
            orders = lead.sudo().order_ids.filtered(lambda order: order.state == 'sale')
            total = 0.0
            for order in orders:
                amount = order.amount_untaxed
                if order.currency_id and currency and order.currency_id != currency:
                    conversion_date = fields.Date.to_date(order.date_order) if order.date_order else fields.Date.context_today(lead)
                    amount = order.currency_id._convert(
                        amount,
                        currency,
                        order.company_id or lead.company_id,
                        conversion_date,
                    )
                total += amount
            lead.marketing_revenue = total

    @api.onchange('social_post_id')
    def _onchange_social_post_id(self):
        post = self.social_post_id
        if not post:
            return
        self.marketing_campaign_id = post.campaign_id
        self.social_platform_id = post.platform_id
        self.social_account_id = post.account_id
        if post.company_id and not self.company_id:
            self.company_id = post.company_id
        if post.campaign_id.utm_campaign_id:
            self.campaign_id = post.campaign_id.utm_campaign_id
        if post.platform_id.medium_id:
            self.medium_id = post.platform_id.medium_id

    @api.onchange('marketing_campaign_id')
    def _onchange_marketing_campaign_id(self):
        if self.marketing_campaign_id:
            if self.marketing_campaign_id.utm_campaign_id:
                self.campaign_id = self.marketing_campaign_id.utm_campaign_id
            if self.marketing_campaign_id.company_id and not self.company_id:
                self.company_id = self.marketing_campaign_id.company_id
        if self.social_post_id and self.marketing_campaign_id and self.social_post_id.campaign_id != self.marketing_campaign_id:
            self.social_post_id = False

    @api.onchange('social_platform_id')
    def _onchange_social_platform_id(self):
        if self.social_platform_id.medium_id:
            self.medium_id = self.social_platform_id.medium_id
        if self.social_account_id and self.social_platform_id and self.social_account_id.platform_id != self.social_platform_id:
            self.social_account_id = False
        if self.social_post_id and self.social_platform_id and self.social_post_id.platform_id != self.social_platform_id:
            self.social_post_id = False

    @api.onchange('social_account_id')
    def _onchange_social_account_id(self):
        if self.social_account_id:
            self.social_platform_id = self.social_account_id.platform_id
            if self.social_account_id.company_id and not self.company_id:
                self.company_id = self.social_account_id.company_id

    @api.model_create_multi
    def create(self, vals_list):
        prepared = [self._prepare_attribution_vals(vals) for vals in vals_list]
        return super().create(prepared)

    def write(self, vals):
        if self.env.context.get('bls_skip_attribution_sync') or not any(
            key in vals for key in ('social_post_id', 'marketing_campaign_id', 'social_platform_id', 'social_account_id')
        ):
            return super().write(vals)
        if len(self) <= 1:
            prepared = self._prepare_attribution_vals(vals, current=self[:1])
            return super(CrmLead, self.with_context(bls_skip_attribution_sync=True)).write(prepared)
        for lead in self:
            super(CrmLead, lead.with_context(bls_skip_attribution_sync=True)).write(
                lead._prepare_attribution_vals(vals, current=lead)
            )
        return True

    def _prepare_attribution_vals(self, vals, current=None):
        vals = dict(vals)
        if vals.get('social_post_id'):
            post = self.env['bls.social.post'].browse(vals['social_post_id'])
            vals.setdefault('marketing_campaign_id', post.campaign_id.id)
            vals.setdefault('social_platform_id', post.platform_id.id)
            vals.setdefault('social_account_id', post.account_id.id)
            if post.company_id and 'company_id' not in vals and not (current and current.company_id):
                vals['company_id'] = post.company_id.id
        campaign_id = vals.get('marketing_campaign_id')
        if campaign_id and 'campaign_id' not in vals:
            campaign = self.env['bls.marketing.campaign'].browse(campaign_id)
            if campaign.utm_campaign_id:
                vals['campaign_id'] = campaign.utm_campaign_id.id
            if campaign.company_id and 'company_id' not in vals and not (current and current.company_id):
                vals['company_id'] = campaign.company_id.id
        platform_id = vals.get('social_platform_id')
        if platform_id and 'medium_id' not in vals:
            platform = self.env['bls.social.platform'].browse(platform_id)
            if platform.medium_id:
                vals['medium_id'] = platform.medium_id.id
        return vals

    @api.constrains(
        'company_id',
        'marketing_campaign_id',
        'social_platform_id',
        'social_account_id',
        'social_post_id',
    )
    def _check_marketing_attribution(self):
        for lead in self:
            campaign = lead.marketing_campaign_id
            post = lead.social_post_id
            account = lead.social_account_id
            if campaign and lead.company_id and campaign.company_id != lead.company_id:
                raise ValidationError(_('The marketing campaign must belong to the same company as the lead.'))
            if post and campaign and post.campaign_id and post.campaign_id != campaign:
                raise ValidationError(_('The social post belongs to a different marketing campaign.'))
            if post and lead.social_platform_id and post.platform_id and post.platform_id != lead.social_platform_id:
                raise ValidationError(_('The social post belongs to a different platform.'))
            if post and lead.company_id and post.company_id != lead.company_id:
                raise ValidationError(_('The social post must belong to the same company as the lead.'))
            if account and lead.company_id and account.company_id != lead.company_id:
                raise ValidationError(_('The social account must belong to the same company as the lead.'))
            if account and lead.social_platform_id and account.platform_id != lead.social_platform_id:
                raise ValidationError(_('The social account belongs to a different platform.'))

    def action_view_marketing_campaign(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Campaign'),
            'res_model': 'bls.marketing.campaign',
            'view_mode': 'form',
            'res_id': self.marketing_campaign_id.id,
        }

    def action_view_social_post(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Social Post'),
            'res_model': 'bls.social.post',
            'view_mode': 'form',
            'res_id': self.social_post_id.id,
        }
