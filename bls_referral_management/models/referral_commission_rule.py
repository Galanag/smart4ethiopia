from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class BlsReferralCommissionRule(models.Model):
    _name = 'bls.referral.commission.rule'
    _description = 'Referral Commission Rule'
    _order = 'company_id, referral_service_id, name'
    _check_company_auto = True

    name = fields.Char(string='Rule Name', required=True)
    company_id = fields.Many2one('res.company', string='Company', required=True,
                                 default=lambda self: self.env.company, index=True)
    referral_service_id = fields.Many2one('bls.referral.service', string='Referral Service',
                                          required=True, check_company=True)
    commission_type = fields.Selection([
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
    ], required=True, default='percentage')
    percentage = fields.Float(string='Percentage (%)')
    fixed_amount = fields.Monetary(string='Fixed Amount')
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id', store=True)
    effective_from = fields.Date(string='Effective From')
    effective_to = fields.Date(string='Effective To')
    active = fields.Boolean(default=True)

    @api.constrains('commission_type', 'percentage', 'fixed_amount', 'effective_from', 'effective_to')
    def _check_rule_values(self):
        for rec in self:
            if rec.commission_type == 'percentage' and not (0.0 <= rec.percentage <= 100.0):
                raise ValidationError(_('Percentage commission must be between 0 and 100.'))
            if rec.commission_type == 'fixed' and rec.fixed_amount < 0:
                raise ValidationError(_('Fixed commission cannot be negative.'))
            if rec.effective_from and rec.effective_to and rec.effective_from > rec.effective_to:
                raise ValidationError(_('Effective From cannot be later than Effective To.'))

    @api.onchange('company_id')
    def _onchange_company_id(self):
        self.referral_service_id = False
