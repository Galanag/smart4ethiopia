from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_referrer = fields.Boolean(string='Is Referrer', tracking=True)
    referral_code = fields.Char(string='Referral Code', copy=False, tracking=True, index=True)
    referral_status = fields.Selection([
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    ], string='Referral Status', default='active', tracking=True)
    referral_count = fields.Integer(compute='_compute_referral_counts')
    converted_referral_count = fields.Integer(compute='_compute_referral_counts')
    commission_count = fields.Integer(compute='_compute_referral_counts')

    _constraints = [
        models.Constraint(
            'unique(referral_code)',
            'Referral code must be unique.',
        ),
    ]

    @api.constrains('is_referrer', 'referral_code')
    def _check_referrer_code(self):
        for partner in self:
            if partner.is_referrer and not partner.referral_code:
                raise ValidationError(_('A referral code is required for a referrer.'))

    @api.depends('is_referrer')
    def _compute_referral_counts(self):
        Referral = self.env['bls.referral']
        Commission = self.env['bls.referral.commission']
        for partner in self:
            if partner.is_referrer:
                partner.referral_count = Referral.search_count([('referrer_id', '=', partner.id)])
                partner.converted_referral_count = Referral.search_count([
                    ('referrer_id', '=', partner.id), ('status', '=', 'converted')
                ])
                partner.commission_count = Commission.search_count([('referrer_id', '=', partner.id)])
            else:
                partner.referral_count = 0
                partner.converted_referral_count = 0
                partner.commission_count = 0

    def action_view_referrals(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Referrals'),
            'res_model': 'bls.referral',
            'view_mode': 'list,kanban,form',
            'domain': [('referrer_id', '=', self.id)],
            'context': {'default_referrer_id': self.id},
        }

    def action_view_converted_referrals(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Converted Referrals'),
            'res_model': 'bls.referral',
            'view_mode': 'list,kanban,form',
            'domain': [('referrer_id', '=', self.id), ('status', '=', 'converted')],
        }

    def action_view_referral_commissions(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Commissions'),
            'res_model': 'bls.referral.commission',
            'view_mode': 'list,kanban,form',
            'domain': [('referrer_id', '=', self.id)],
        }
