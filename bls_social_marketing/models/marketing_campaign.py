from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class BlsMarketingCampaign(models.Model):
    _name = 'bls.marketing.campaign'
    _description = 'Marketing Campaign'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'bls.marketing.document.mixin']
    _order = 'date_start desc, id desc'
    _check_company_auto = True
    _rec_names_search = ['name', 'reference']

    _STATE_TRANSITIONS = {
        'draft': {'planned', 'running', 'cancelled'},
        'planned': {'running', 'cancelled', 'draft'},
        'running': {'completed', 'cancelled'},
        'completed': {'draft'},
        'cancelled': {'draft'},
    }

    reference = fields.Char(
        string='Campaign Reference',
        copy=False,
        readonly=True,
        index=True,
    )
    name = fields.Char(string='Campaign Name', required=True, tracking=True, translate=True)
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
        tracking=True,
    )
    currency_id = fields.Many2one(
        'res.currency',
        related='company_id.currency_id',
        store=True,
    )
    objective = fields.Text(tracking=True)
    date_start = fields.Date(string='Start Date', tracking=True)
    date_end = fields.Date(string='End Date', tracking=True)
    user_id = fields.Many2one(
        'res.users',
        string='Responsible User',
        required=True,
        default=lambda self: self.env.user,
        tracking=True,
        index=True,
        domain=[('share', '=', False)],
    )
    team_id = fields.Many2one(
        'crm.team',
        string='Marketing Team',
        check_company=True,
        tracking=True,
    )
    target_audience = fields.Text(string='Target Audience')
    budget = fields.Monetary(currency_field='currency_id', tracking=True)
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('planned', 'Planned'),
            ('running', 'Running'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        required=True,
        default='draft',
        copy=False,
        tracking=True,
        index=True,
        group_expand=True,
    )
    product_ids = fields.Many2many(
        'product.template',
        'bls_marketing_campaign_product_rel',
        'campaign_id',
        'product_id',
        string='Related Products / Services',
        check_company=True,
    )
    utm_campaign_id = fields.Many2one(
        'utm.campaign',
        string='CRM Campaign',
        copy=False,
        readonly=True,
        help='Standard CRM campaign kept in sync so existing source reporting still works.',
    )
    post_ids = fields.One2many('bls.social.post', 'campaign_id', string='Social Posts')
    lead_ids = fields.One2many('crm.lead', 'marketing_campaign_id', string='CRM Leads')
    meeting_ids = fields.One2many('calendar.event', 'marketing_campaign_id', string='Meetings')
    document_ids = fields.One2many('bls.marketing.document', 'campaign_id', string='Documents')
    notes = fields.Text()
    active = fields.Boolean(default=True)
    post_count = fields.Integer(compute='_compute_post_count', store=True)
    document_count = fields.Integer(compute='_compute_document_count')
    meeting_count = fields.Integer(compute='_compute_meeting_count')
    lead_count = fields.Integer(compute='_compute_lead_statistics', store=True)
    opportunity_count = fields.Integer(compute='_compute_lead_statistics', store=True)
    won_count = fields.Integer(string='Won Opportunities', compute='_compute_lead_statistics', store=True)
    sale_order_count = fields.Integer(string='Sales', compute='_compute_lead_statistics', store=True)
    revenue_total = fields.Monetary(
        string='Attributed Revenue',
        currency_field='currency_id',
        compute='_compute_lead_statistics',
        store=True,
    )

    _reference_unique = models.Constraint(
        'UNIQUE(reference)',
        'The campaign reference must be unique.',
    )

    @api.depends('reference', 'name')
    def _compute_display_name(self):
        for campaign in self:
            if campaign.reference and campaign.name:
                campaign.display_name = f'{campaign.reference} - {campaign.name}'
            else:
                campaign.display_name = campaign.name or campaign.reference or ''

    @api.depends('post_ids')
    def _compute_post_count(self):
        for campaign in self:
            campaign.post_count = len(campaign.post_ids)

    @api.depends('document_ids')
    def _compute_document_count(self):
        for campaign in self:
            campaign.document_count = len(campaign.document_ids)

    @api.depends('meeting_ids')
    def _compute_meeting_count(self):
        for campaign in self:
            campaign.meeting_count = len(campaign.meeting_ids)

    @api.depends(
        'company_id',
        'currency_id',
        'lead_ids.type',
        'lead_ids.active',
        'lead_ids.won_status',
        'lead_ids.order_ids.state',
        'lead_ids.order_ids.amount_untaxed',
        'lead_ids.order_ids.currency_id',
        'lead_ids.order_ids.date_order',
        'lead_ids.order_ids.company_id',
    )
    def _compute_lead_statistics(self):
        for campaign in self:
            leads = campaign.sudo().lead_ids
            campaign.lead_count = len(leads.filtered(lambda lead: lead.type == 'lead' and lead.active))
            campaign.opportunity_count = len(leads.filtered(
                lambda lead: lead.type == 'opportunity' and lead.active
            ))
            campaign.won_count = len(leads.filtered(lambda lead: lead.won_status == 'won'))
            orders = leads.order_ids.filtered(lambda order: order.state == 'sale')
            campaign.sale_order_count = len(orders)
            currency = campaign.currency_id or campaign.company_id.currency_id
            total = 0.0
            for order in orders:
                amount = order.amount_untaxed
                if currency and order.currency_id and order.currency_id != currency:
                    conversion_date = fields.Date.to_date(order.date_order) if order.date_order else fields.Date.context_today(campaign)
                    amount = order.currency_id._convert(
                        amount,
                        currency,
                        order.company_id or campaign.company_id,
                        conversion_date,
                    )
                total += amount
            campaign.revenue_total = total

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('state', 'draft') != 'draft':
                raise UserError(_('New campaigns start in draft.'))
            if not vals.get('reference'):
                sequence = self.env['ir.sequence'].next_by_code('bls.marketing.campaign')
                if not sequence:
                    raise UserError(_('Configure a sequence for marketing campaigns.'))
                vals['reference'] = sequence
        campaigns = super().create(vals_list)
        campaigns._sync_utm_campaign()
        return campaigns

    def write(self, vals):
        if 'state' in vals:
            self._check_state_transition(vals['state'])
        result = super().write(vals)
        if 'name' in vals or 'user_id' in vals:
            self._sync_utm_campaign()
        return result

    def unlink(self):
        blocked = self.filtered(lambda campaign: campaign.state not in ('draft', 'cancelled'))
        if blocked and not self.env.context.get('bls_force_unlink'):
            raise UserError(_(
                'Cancel campaigns before deleting them: %(names)s',
                names=', '.join(blocked.mapped('display_name')),
            ))
        return super().unlink()

    def _check_state_transition(self, new_state):
        for campaign in self:
            if campaign.state == new_state:
                continue
            allowed = self._STATE_TRANSITIONS.get(campaign.state, set())
            if new_state not in allowed:
                raise UserError(_(
                    'Cannot change %(campaign)s from %(old)s to %(new)s.',
                    campaign=campaign.display_name,
                    old=dict(self._fields['state'].selection).get(campaign.state, campaign.state),
                    new=dict(self._fields['state'].selection).get(new_state, new_state),
                ))

    def _sync_utm_campaign(self):
        for campaign in self:
            if campaign.utm_campaign_id:
                campaign.utm_campaign_id.write({
                    'title': campaign.name,
                    'user_id': campaign.user_id.id or self.env.uid,
                })
                continue
            utm_campaign = self.env['utm.campaign'].create({
                'title': campaign.name,
                'user_id': campaign.user_id.id or self.env.uid,
            })
            campaign.utm_campaign_id = utm_campaign

    def _marketing_document_domain(self):
        self.ensure_one()
        return [('campaign_id', '=', self.id)]

    def _marketing_document_context(self):
        self.ensure_one()
        return {
            'default_campaign_id': self.id,
            'default_company_id': self.company_id.id,
            'default_user_id': self.env.user.id,
        }

    def action_plan(self):
        self.write({'state': 'planned'})

    def action_start(self):
        self.write({'state': 'running'})

    def action_complete(self):
        self.write({'state': 'completed'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_reset_draft(self):
        self.write({'state': 'draft'})

    def action_view_posts(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Social Posts'),
            'res_model': 'bls.social.post',
            'view_mode': 'kanban,list,form,calendar',
            'domain': [('campaign_id', '=', self.id)],
            'context': {
                'default_campaign_id': self.id,
                'default_company_id': self.company_id.id,
                'default_user_id': self.user_id.id,
            },
        }

    def _lead_action(self, name, domain, lead_type):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': name,
            'res_model': 'crm.lead',
            'view_mode': 'list,kanban,form',
            'domain': domain,
            'context': {
                'default_type': lead_type,
                'default_marketing_campaign_id': self.id,
                'default_campaign_id': self.utm_campaign_id.id,
                'default_company_id': self.company_id.id,
                'default_user_id': self.env.user.id,
                'default_name': self.name,
            },
        }

    def action_view_leads(self):
        self.ensure_one()
        return self._lead_action(
            _('CRM Leads'),
            [('marketing_campaign_id', '=', self.id), ('type', '=', 'lead')],
            'lead',
        )

    def action_view_opportunities(self):
        self.ensure_one()
        return self._lead_action(
            _('Opportunities'),
            [('marketing_campaign_id', '=', self.id), ('type', '=', 'opportunity')],
            'opportunity',
        )

    def action_view_sales(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Sales'),
            'res_model': 'sale.order',
            'view_mode': 'list,form',
            'domain': [('marketing_campaign_id', '=', self.id), ('state', '=', 'sale')],
            'context': {'default_company_id': self.company_id.id},
        }

    @api.constrains('date_start', 'date_end')
    def _check_dates(self):
        for campaign in self:
            if campaign.date_start and campaign.date_end and campaign.date_end < campaign.date_start:
                raise ValidationError(_('The campaign end date must be on or after the start date.'))
