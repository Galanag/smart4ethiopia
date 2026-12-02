from odoo import api, fields, models, _, Command
from odoo.exceptions import UserError, ValidationError


class BlsReferralCommission(models.Model):
    _name = 'bls.referral.commission'
    _description = 'Referral Commission'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc, id desc'
    _check_company_auto = True

    name = fields.Char(string='Reference', required=True, copy=False, readonly=True,
                       default=lambda self: self.env['ir.sequence'].next_by_code('bls.referral.commission') or 'New')
    referral_id = fields.Many2one('bls.referral', required=True, ondelete='cascade', tracking=True, check_company=True)
    referrer_id = fields.Many2one('res.partner', required=True, tracking=True, check_company=True)
    company_id = fields.Many2one('res.company', required=True, default=lambda self: self.env.company,
                                 index=True)
    referral_service_id = fields.Many2one('bls.referral.service', string='Service', tracking=True, check_company=True)
    sale_order_id = fields.Many2one('sale.order', string='Sales Order', check_company=True)
    invoice_id = fields.Many2one('account.move', string='Invoice', check_company=True)
    payment_ids = fields.Many2many('account.payment', string='Customer Payments', copy=False, check_company=True)
    commission_rule_id = fields.Many2one('bls.referral.commission.rule', string='Commission Rule',
                                          required=True, check_company=True)
    commission_type = fields.Selection([('percentage', 'Percentage'), ('fixed', 'Fixed Amount')],
                                       required=True, tracking=True)
    commission_rate = fields.Float(string='Commission Rate (%)', tracking=True)
    fixed_amount = fields.Monetary(string='Fixed Amount', tracking=True)
    customer_paid_amount = fields.Monetary(string='Customer Paid Amount', tracking=True, aggregator='sum')
    commission_amount = fields.Monetary(string='Commission Amount', compute='_compute_commission_amount', store=True,
                                         tracking=True, aggregator='sum')
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id', store=True)
    status = fields.Selection([
        ('pending', 'Pending'), ('eligible', 'Eligible'), ('approved', 'Approved'),
        ('paid', 'Paid'), ('cancelled', 'Cancelled'),
    ], default='pending', required=True, tracking=True, index=True)
    eligible_date = fields.Date(tracking=True)
    approved_date = fields.Date(tracking=True)
    approved_by_id = fields.Many2one('res.users', string='Approved By', tracking=True)
    commission_payment_date = fields.Date(string='Commission Payment Date', tracking=True)
    payment_reference = fields.Char(string='Payment Reference', tracking=True)
    notes = fields.Text()

    _constraints = [
        models.Constraint(
            'unique(referral_id, invoice_id)',
            'A commission already exists for this referral and invoice.',
        ),
    ]

    @api.depends('commission_type', 'commission_rate', 'fixed_amount', 'customer_paid_amount')
    def _compute_commission_amount(self):
        for rec in self:
            if rec.commission_type == 'percentage':
                rec.commission_amount = rec.customer_paid_amount * rec.commission_rate / 100.0
            else:
                rec.commission_amount = rec.fixed_amount

    @api.onchange('commission_rule_id')
    def _onchange_commission_rule_id(self):
        for rec in self:
            rule = rec.commission_rule_id
            if rule:
                rec.commission_type = rule.commission_type
                rec.commission_rate = rule.percentage
                rec.fixed_amount = rule.fixed_amount

    def action_approve(self):
        self.ensure_one()
        if self.status != 'eligible':
            raise UserError(_('Only eligible commissions can be approved.'))
        if self.customer_paid_amount <= 0:
            raise UserError(_('A commission cannot be approved before customer payment is recorded.'))
        self.write({'status': 'approved', 'approved_date': fields.Date.context_today(self),
                    'approved_by_id': self.env.user.id})

    def action_pay(self):
        self.ensure_one()
        if self.status != 'approved':
            raise UserError(_('Only approved commissions can be marked as paid.'))
        if not self.payment_reference:
            raise UserError(_('Enter a payment reference before marking the commission as paid.'))
        self.write({'status': 'paid', 'commission_payment_date': fields.Date.context_today(self)})

    def action_cancel(self):
        self.ensure_one()
        if self.status == 'paid':
            raise UserError(_('A paid commission cannot be cancelled.'))
        self.status = 'cancelled'

    def action_reset_to_eligible(self):
        self.ensure_one()
        if self.status != 'cancelled':
            raise UserError(_('Only cancelled commissions can be restored.'))
        if self.customer_paid_amount <= 0:
            raise UserError(_('This commission has no customer payment and cannot be restored as eligible.'))
        self.status = 'eligible'

    def action_view_referral(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'name': _('Referral'), 'res_model': 'bls.referral',
                'view_mode': 'form', 'res_id': self.referral_id.id, 'target': 'current'}

    def action_view_invoice(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'name': _('Invoice'), 'res_model': 'account.move',
                'view_mode': 'form', 'res_id': self.invoice_id.id, 'target': 'current'}

    @api.model
    def _find_rule(self, service, company, date):
        if not service:
            return self.env['bls.referral.commission.rule']
        domain = [
            ('company_id', '=', company.id), ('referral_service_id', '=', service.id),
            ('active', '=', True),
            '|', ('effective_from', '=', False), ('effective_from', '<=', date),
            '|', ('effective_to', '=', False), ('effective_to', '>=', date),
        ]
        return self.env['bls.referral.commission.rule'].search(domain, order='effective_from desc, id desc', limit=1)

    @api.model
    def create_from_invoice(self, invoice):
        if not invoice or invoice.move_type != 'out_invoice' or not invoice.referral_id:
            return self.env['bls.referral.commission']
        referral = invoice.referral_id
        existing = self.search([('referral_id', '=', referral.id), ('invoice_id', '=', invoice.id)], limit=1)
        if existing:
            return existing
        rule = referral.referral_service_id.default_commission_rule_id
        if not rule or not rule.active or rule.company_id != invoice.company_id:
            rule = self._find_rule(referral.referral_service_id, invoice.company_id, invoice.invoice_date or invoice.date)
        if not rule:
            invoice.message_post(body=_('No active commission rule was found for referral service %s. Commission remains uncreated.') % referral.referral_service_id.display_name)
            return self.env['bls.referral.commission']
        commission = self.create({
            'referral_id': referral.id,
            'referrer_id': referral.referrer_id.id,
            'company_id': invoice.company_id.id,
            'referral_service_id': referral.referral_service_id.id,
            'sale_order_id': referral.sale_order_id.id,
            'invoice_id': invoice.id,
            'commission_rule_id': rule.id,
            'commission_type': rule.commission_type,
            'commission_rate': rule.percentage,
            'fixed_amount': rule.fixed_amount,
            'status': 'pending',
        })
        return commission

    def _update_from_customer_payment(self):
        for commission in self:
            invoice = commission.invoice_id
            if not invoice or invoice.move_type != 'out_invoice':
                continue
            paid_invoice_currency = max(invoice.amount_total - invoice.amount_residual, 0.0)
            paid = invoice.currency_id._convert(
                paid_invoice_currency, invoice.company_id.currency_id, invoice.company_id, invoice.date or fields.Date.context_today(self)
            )
            payments = invoice.reconciled_payment_ids.filtered(
                lambda p: p.partner_type == 'customer' and p.payment_type == 'inbound'
            )
            vals = {
                'customer_paid_amount': paid,
                'payment_ids': [Command.set(payments.ids)],
            }
            if paid > 0 and commission.status == 'pending':
                vals.update({'status': 'eligible', 'eligible_date': fields.Date.context_today(self)})
            commission.write(vals)
