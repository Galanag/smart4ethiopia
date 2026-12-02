from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class BlsReferral(models.Model):
    _name = 'bls.referral'
    _description = 'Referral'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'referral_date desc, id desc'
    _check_company_auto = True

    name = fields.Char(string='Reference', required=True, copy=False, readonly=True,
                       default=lambda self: self.env['ir.sequence'].next_by_code('bls.referral') or 'New')
    referral_date = fields.Date(default=fields.Date.context_today, required=True, tracking=True)
    referrer_id = fields.Many2one('res.partner', string='Referrer', required=True,
                                  domain="[('is_referrer', '=', True), ('referral_status', '=', 'active')]",
                                  tracking=True, check_company=True)
    referral_code = fields.Char(related='referrer_id.referral_code', store=True, index=True)
    company_id = fields.Many2one('res.company', required=True, default=lambda self: self.env.company,
                                 index=True, tracking=True)
    referral_service_id = fields.Many2one('bls.referral.service', string='Referral Service',
                                          required=True, tracking=True, check_company=True)
    referred_customer_name = fields.Char(required=True, tracking=True)
    referred_customer_phone = fields.Char(string='Phone')
    referred_customer_email = fields.Char(string='Email')
    customer_id = fields.Many2one('res.partner', string='Customer', check_company=True, tracking=True)
    crm_lead_id = fields.Many2one('crm.lead', string='CRM Lead / Opportunity', tracking=True, check_company=True)
    sale_order_id = fields.Many2one('sale.order', string='Sales Order', tracking=True, check_company=True)
    invoice_id = fields.Many2one('account.move', string='Invoice', tracking=True, check_company=True)
    status = fields.Selection([
        ('submitted', 'Submitted'),
        ('in_progress', 'In Progress'),
        ('converted', 'Converted'),
        ('lost', 'Lost'),
        ('cancelled', 'Cancelled'),
    ], default='submitted', tracking=True, index=True)
    notes = fields.Text()
    commission_ids = fields.One2many('bls.referral.commission', 'referral_id', string='Commissions')
    referral_count = fields.Integer(compute='_compute_counts')
    commission_count = fields.Integer(compute='_compute_counts')
    converted = fields.Boolean(compute='_compute_converted', store=True)
    crm_stage_id = fields.Many2one('crm.stage', related='crm_lead_id.stage_id', store=True)
    crm_probability = fields.Float(related='crm_lead_id.probability', store=True)
    sale_amount_total = fields.Monetary(related='sale_order_id.amount_total', currency_field='currency_id', store=True, aggregator='sum')
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id', store=True)
    customer_paid_amount = fields.Monetary(compute='_compute_customer_paid_amount', currency_field='currency_id', store=True, aggregator='sum')

    # SQL constraints replaced with models.Constraint in Odoo 19
    _constraints = [
        models.Constraint(
            'unique(name, company_id)',
            'Referral reference must be unique per company.',
        ),
    ]

    @api.depends('commission_ids', 'commission_ids.referral_id')
    def _compute_counts(self):
        for rec in self:
            rec.referral_count = 1
            rec.commission_count = len(rec.commission_ids)

    @api.depends('status')
    def _compute_converted(self):
        for rec in self:
            rec.converted = rec.status == 'converted'

    @api.depends('invoice_id', 'invoice_id.amount_total', 'invoice_id.amount_residual', 'invoice_id.move_type')
    def _compute_customer_paid_amount(self):
        for rec in self:
            invoice = rec.invoice_id
            if invoice and invoice.move_type == 'out_invoice':
                rec.customer_paid_amount = max(invoice.amount_total - invoice.amount_residual, 0.0)
            else:
                rec.customer_paid_amount = 0.0

    @api.constrains('referrer_id', 'company_id')
    def _check_referrer_company(self):
        for rec in self:
            if rec.referrer_id.company_id and rec.referrer_id.company_id != rec.company_id:
                raise ValidationError(_('The referrer belongs to another company.'))

    @api.onchange('referrer_id')
    def _onchange_referrer_id(self):
        if self.referrer_id and self.referrer_id.company_id:
            self.company_id = self.referrer_id.company_id

    def action_create_lead(self):
        self.ensure_one()
        if self.crm_lead_id:
            raise UserError(_('A CRM lead/opportunity is already linked to this referral.'))
        if self.referrer_id.referral_status != 'active':
            raise UserError(_('The selected referrer is inactive.'))
        vals = {
            'name': _('Referral: %s') % self.referred_customer_name,
            'partner_name': self.referred_customer_name,
            'contact_name': self.referred_customer_name,
            'phone': self.referred_customer_phone,
            'email_from': self.referred_customer_email,
            'company_id': self.company_id.id,
            'referral_id': self.id,
            'referrer_id': self.referrer_id.id,
        }
        service = self.referral_service_id
        if service.team_id:
            vals['team_id'] = service.team_id.id
        source = self.env.ref('bls_referral_management.source_referral', raise_if_not_found=False)
        if source:
            vals['source_id'] = source.id
        lead = self.env['crm.lead'].create(vals)
        self.write({'crm_lead_id': lead.id, 'status': 'in_progress'})
        return lead._get_records_action() if hasattr(lead, '_get_records_action') else {
            'type': 'ir.actions.act_window', 'res_model': 'crm.lead', 'view_mode': 'form', 'res_id': lead.id
        }

    def action_link_existing_lead(self):
        self.ensure_one()
        if not self.crm_lead_id:
            raise UserError(_('Use the CRM Lead / Opportunity field to select an existing lead, then save.'))
        self.status = 'in_progress'
        return self.action_view_lead()

    def action_view_lead(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'name': _('Opportunity'), 'res_model': 'crm.lead',
                'view_mode': 'form', 'res_id': self.crm_lead_id.id, 'target': 'current'}

    def action_view_sale(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'name': _('Sales Order'), 'res_model': 'sale.order',
                'view_mode': 'form', 'res_id': self.sale_order_id.id, 'target': 'current'}

    def action_view_invoice(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'name': _('Invoice'), 'res_model': 'account.move',
                'view_mode': 'form', 'res_id': self.invoice_id.id, 'target': 'current'}

    def action_view_commissions(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'name': _('Commissions'), 'res_model': 'bls.referral.commission',
                'view_mode': 'list,kanban,form', 'domain': [('referral_id', '=', self.id)],
                'context': {'default_referral_id': self.id}}

    def action_cancel(self):
        self.ensure_one()
        if self.status == 'converted':
            raise UserError(_('A converted referral cannot be cancelled.'))
        self.status = 'cancelled'

    def action_reset_to_submitted(self):
        self.ensure_one()
        if self.commission_ids:
            raise UserError(_('A referral with commission records cannot be reset.'))
        self.status = 'submitted'
