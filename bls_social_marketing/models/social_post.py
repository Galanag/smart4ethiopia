from datetime import datetime, time

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class BlsSocialPost(models.Model):
    _name = 'bls.social.post'
    _description = 'Social Post'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'bls.marketing.document.mixin']
    _order = 'planned_datetime desc, id desc'
    _check_company_auto = True
    _rec_names_search = ['name', 'reference']

    _STATE_TRANSITIONS = {
        'draft': {'to_approve', 'cancelled'},
        'to_approve': {'approved', 'rejected', 'cancelled'},
        'rejected': {'to_approve', 'draft', 'cancelled'},
        'approved': {'scheduled', 'published', 'cancelled'},
        'scheduled': {'published', 'cancelled'},
        'published': set(),
        'cancelled': {'draft'},
    }
    _APPROVAL_STATES = {'approved', 'rejected'}

    reference = fields.Char(copy=False, readonly=True, index=True)
    name = fields.Char(string='Title', required=True, tracking=True, translate=True)
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        index=True,
        tracking=True,
    )
    campaign_id = fields.Many2one(
        'bls.marketing.campaign',
        string='Campaign',
        check_company=True,
        ondelete='restrict',
        tracking=True,
        index=True,
    )
    platform_id = fields.Many2one(
        'bls.social.platform',
        string='Social Platform',
        ondelete='restrict',
        tracking=True,
        index=True,
    )
    platform_color = fields.Integer(related='platform_id.color')
    account_id = fields.Many2one(
        'bls.social.account',
        string='Social Account',
        check_company=True,
        ondelete='restrict',
        tracking=True,
    )
    content_type_id = fields.Many2one(
        'bls.social.content.type',
        string='Content Type',
        ondelete='restrict',
        tracking=True,
    )
    caption = fields.Text(string='Caption / Content', translate=True)
    media_attachment_ids = fields.Many2many(
        'ir.attachment',
        'bls_social_post_media_rel',
        'post_id',
        'attachment_id',
        string='Media Attachments',
    )
    planned_date = fields.Date(string='Planned Publish Date', tracking=True, index=True)
    planned_time = fields.Float(string='Planned Publish Time')
    planned_datetime = fields.Datetime(
        string='Planned Publication',
        compute='_compute_planned_datetime',
        store=True,
        index=True,
    )
    user_id = fields.Many2one(
        'res.users',
        string='Responsible User',
        required=True,
        default=lambda self: self.env.user,
        tracking=True,
        index=True,
        domain=[('share', '=', False)],
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('to_approve', 'For Approval'),
            ('approved', 'Approved'),
            ('scheduled', 'Scheduled'),
            ('published', 'Published'),
            ('rejected', 'Rejected'),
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
    approval_status = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('to_approve', 'For Approval'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
            ('cancelled', 'Cancelled'),
        ],
        string='Approval Status',
        compute='_compute_workflow_status',
        store=True,
        tracking=True,
    )
    publication_status = fields.Selection(
        selection=[
            ('unpublished', 'Unpublished'),
            ('scheduled', 'Scheduled'),
            ('published', 'Published'),
            ('cancelled', 'Cancelled'),
        ],
        string='Publication Status',
        compute='_compute_workflow_status',
        store=True,
        tracking=True,
    )
    actual_publish_date = fields.Date(string='Actual Publish Date', copy=False, tracking=True)
    external_url = fields.Char(string='External Post URL', copy=False)
    notes = fields.Text()
    reject_reason = fields.Text(string='Rejection Reason', copy=False, tracking=True)
    lead_ids = fields.One2many('crm.lead', 'social_post_id', string='CRM Leads')
    lead_count = fields.Integer(compute='_compute_lead_count', store=True)
    document_ids = fields.One2many('bls.marketing.document', 'post_id', string='Documents')
    document_count = fields.Integer(compute='_compute_document_count')
    active = fields.Boolean(default=True)
    reach = fields.Integer(copy=False)
    impressions = fields.Integer(copy=False)
    clicks = fields.Integer(copy=False)
    likes = fields.Integer(copy=False)
    comments = fields.Integer(copy=False)
    shares = fields.Integer(copy=False)
    followers_gained = fields.Integer(string='Followers Gained', copy=False)

    _reference_unique = models.Constraint(
        'UNIQUE(reference)',
        'The post reference must be unique.',
    )

    @api.depends('reference', 'name')
    def _compute_display_name(self):
        for post in self:
            if post.reference and post.name:
                post.display_name = f'{post.reference} - {post.name}'
            else:
                post.display_name = post.name or post.reference or ''

    @api.depends('planned_date', 'planned_time', 'user_id', 'user_id.tz')
    def _compute_planned_datetime(self):
        for post in self:
            if not post.planned_date:
                post.planned_datetime = False
                continue
            total_minutes = int(round((post.planned_time or 0.0) * 60))
            total_minutes = max(0, min(total_minutes, (24 * 60) - 1))
            hours, minutes = divmod(total_minutes, 60)
            naive = datetime.combine(post.planned_date, time(hours, minutes))
            tzname = post.user_id.tz or self.env.user.tz or 'UTC'
            try:
                timezone = pytz.timezone(tzname)
            except pytz.UnknownTimeZoneError:
                timezone = pytz.UTC
            post.planned_datetime = timezone.localize(naive).astimezone(pytz.UTC).replace(tzinfo=None)

    @api.depends('state')
    def _compute_workflow_status(self):
        for post in self:
            if post.state in ('approved', 'scheduled', 'published'):
                post.approval_status = 'approved'
            elif post.state == 'to_approve':
                post.approval_status = 'to_approve'
            elif post.state == 'rejected':
                post.approval_status = 'rejected'
            elif post.state == 'cancelled':
                post.approval_status = 'cancelled'
            else:
                post.approval_status = 'draft'
            if post.state == 'scheduled':
                post.publication_status = 'scheduled'
            elif post.state == 'published':
                post.publication_status = 'published'
            elif post.state == 'cancelled':
                post.publication_status = 'cancelled'
            else:
                post.publication_status = 'unpublished'

    @api.depends('lead_ids')
    def _compute_lead_count(self):
        for post in self:
            post.lead_count = len(post.lead_ids)

    @api.depends('document_ids')
    def _compute_document_count(self):
        for post in self:
            post.document_count = len(post.document_ids)

    @api.onchange('campaign_id')
    def _onchange_campaign_id(self):
        if self.campaign_id:
            self.company_id = self.campaign_id.company_id
            if self.account_id and self.account_id.company_id != self.campaign_id.company_id:
                self.account_id = False

    @api.onchange('account_id')
    def _onchange_account_id(self):
        if self.account_id:
            self.platform_id = self.account_id.platform_id
            self.company_id = self.account_id.company_id

    @api.onchange('platform_id')
    def _onchange_platform_id(self):
        if self.account_id and self.platform_id and self.account_id.platform_id != self.platform_id:
            self.account_id = False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('state', 'draft') != 'draft':
                raise UserError(_('New social posts start in draft.'))
            if not vals.get('reference'):
                sequence = self.env['ir.sequence'].next_by_code('bls.social.post')
                if not sequence:
                    raise UserError(_('Configure a sequence for social posts.'))
                vals['reference'] = sequence
            self._fill_company_from_links(vals)
        posts = super().create(vals_list)
        posts._link_media_attachments()
        return posts

    def write(self, vals):
        vals = dict(vals)
        if 'state' in vals:
            self._check_state_transition(vals)
            if vals['state'] == 'published' and 'actual_publish_date' not in vals:
                return self._write_published(vals)
            if vals['state'] == 'to_approve':
                vals = dict(vals, reject_reason=vals.get('reject_reason', False))
        result = super().write(vals)
        if 'media_attachment_ids' in vals:
            self._link_media_attachments()
        return result

    def _write_published(self, vals):
        dated = self.filtered('actual_publish_date')
        undated = self - dated
        result = True
        if dated:
            result = super(BlsSocialPost, dated).write(vals)
        if undated:
            published_vals = dict(vals, actual_publish_date=fields.Date.context_today(self))
            result = super(BlsSocialPost, undated).write(published_vals) and result
        if 'media_attachment_ids' in vals:
            self._link_media_attachments()
        return result

    def unlink(self):
        blocked = self.filtered(lambda post: post.state not in ('draft', 'rejected', 'cancelled'))
        if blocked and not self.env.context.get('bls_force_unlink'):
            raise UserError(_(
                'Only draft, rejected or cancelled posts can be deleted: %(names)s',
                names=', '.join(blocked.mapped('display_name')),
            ))
        return super().unlink()

    def copy(self, default=None):
        default = dict(default or {})
        default.setdefault('state', 'draft')
        default.setdefault('actual_publish_date', False)
        default.setdefault('external_url', False)
        default.setdefault('reject_reason', False)
        return super().copy(default)

    @api.model
    def _fill_company_from_links(self, vals):
        if vals.get('campaign_id') and not vals.get('company_id'):
            campaign = self.env['bls.marketing.campaign'].browse(vals['campaign_id'])
            vals['company_id'] = campaign.company_id.id
        if vals.get('account_id'):
            account = self.env['bls.social.account'].browse(vals['account_id'])
            vals.setdefault('platform_id', account.platform_id.id)
            vals.setdefault('company_id', account.company_id.id)

    def _link_media_attachments(self):
        for post in self:
            attachments = post.media_attachment_ids.filtered(
                lambda attachment: attachment.res_model != post._name or attachment.res_id != post.id
            )
            if attachments:
                attachments.sudo().write({'res_model': post._name, 'res_id': post.id})

    def _check_manager(self):
        if self.env.su:
            return
        if not self.env.user.has_group('bls_social_marketing.group_social_marketing_manager'):
            raise AccessError(_('Only Social Marketing Managers can approve or reject posts.'))

    def _check_state_transition(self, vals):
        new_state = vals['state']
        labels = dict(self._fields['state'].selection)
        if new_state in self._APPROVAL_STATES:
            self._check_manager()
        for post in self:
            if post.state == new_state:
                continue
            allowed = self._STATE_TRANSITIONS.get(post.state, set())
            if new_state not in allowed:
                raise UserError(_(
                    'Cannot change %(post)s from %(old)s to %(new)s.',
                    post=post.display_name,
                    old=labels.get(post.state, post.state),
                    new=labels.get(new_state, new_state),
                ))
            if new_state in ('to_approve', 'approved', 'scheduled', 'published'):
                post._check_ready(vals)
            if new_state == 'scheduled' and not vals.get('planned_date', post.planned_date):
                raise UserError(_('Set a planned publish date before scheduling %(post)s.', post=post.display_name))
            if new_state == 'rejected' and not vals.get('reject_reason'):
                raise UserError(_('A rejection reason is required.'))

    def _check_ready(self, vals):
        self.ensure_one()
        caption = vals.get('caption', self.caption)
        platform_id = vals.get('platform_id', self.platform_id.id)
        content_type_id = vals.get('content_type_id', self.content_type_id.id)
        if not caption or not platform_id or not content_type_id:
            raise UserError(_(
                'Caption, social platform and content type are required before %(post)s can leave draft.',
                post=self.display_name,
            ))

    @api.constrains('company_id', 'campaign_id', 'account_id', 'platform_id', 'planned_time')
    def _check_links(self):
        for post in self:
            if post.campaign_id and post.campaign_id.company_id != post.company_id:
                raise ValidationError(_('The campaign must belong to the same company as the social post.'))
            if post.account_id and post.account_id.company_id != post.company_id:
                raise ValidationError(_('The social account must belong to the same company as the social post.'))
            if post.account_id and post.platform_id and post.account_id.platform_id != post.platform_id:
                raise ValidationError(_('The social account belongs to a different platform.'))
            if post.planned_time and (post.planned_time < 0 or post.planned_time >= 24):
                raise ValidationError(_('Planned publish time must be between 00:00 and 23:59.'))

    @api.constrains('reach', 'impressions', 'clicks', 'likes', 'comments', 'shares')
    def _check_metrics(self):
        metric_names = ('reach', 'impressions', 'clicks', 'likes', 'comments', 'shares')
        for post in self:
            for metric_name in metric_names:
                if post[metric_name] < 0:
                    raise ValidationError(_('Engagement metrics cannot be negative.'))

    def _marketing_document_domain(self):
        self.ensure_one()
        return [('post_id', '=', self.id)]

    def _marketing_document_context(self):
        self.ensure_one()
        return {
            'default_post_id': self.id,
            'default_campaign_id': self.campaign_id.id,
            'default_company_id': self.company_id.id,
            'default_user_id': self.env.user.id,
        }

    def action_submit(self):
        self.write({'state': 'to_approve'})

    def action_approve(self):
        self.write({'state': 'approved'})

    def action_reject(self, reason):
        self.write({'state': 'rejected', 'reject_reason': reason})

    def action_open_reject_wizard(self):
        self._check_manager()
        if any(post.state != 'to_approve' for post in self):
            raise UserError(_('Only posts waiting for approval can be rejected.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Reject Post'),
            'res_model': 'bls.social.post.reject',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_post_ids': [(6, 0, self.ids)]},
        }

    def action_schedule(self):
        self.write({'state': 'scheduled'})

    def action_mark_published(self):
        self.write({'state': 'published'})

    def action_cancel(self):
        self.write({'state': 'cancelled'})

    def action_reset_draft(self):
        self.write({'state': 'draft'})

    def action_view_campaign(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Campaign'),
            'res_model': 'bls.marketing.campaign',
            'view_mode': 'form',
            'res_id': self.campaign_id.id,
        }

    def action_view_leads(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('CRM Leads'),
            'res_model': 'crm.lead',
            'view_mode': 'list,kanban,form',
            'domain': [('social_post_id', '=', self.id)],
            'context': {
                'default_social_post_id': self.id,
                'default_marketing_campaign_id': self.campaign_id.id,
                'default_social_platform_id': self.platform_id.id,
                'default_social_account_id': self.account_id.id,
                'default_company_id': self.company_id.id,
                'default_type': 'lead',
            },
        }
