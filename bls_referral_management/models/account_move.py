from odoo import api, fields, models, _


class AccountMove(models.Model):
    _inherit = 'account.move'

    referral_id = fields.Many2one('bls.referral', string='Referral', readonly=True, copy=False, tracking=True,
                                  check_company=True)
    referrer_id = fields.Many2one('res.partner', string='Referrer', readonly=True, copy=False, tracking=True,
                                  check_company=True)
    referral_commission_id = fields.Many2one('bls.referral.commission', string='Referral Commission',
                                             compute='_compute_referral_commission', search='_search_referral_commission')

    @api.depends('referral_id')
    def _compute_referral_commission(self):
        Commission = self.env['bls.referral.commission']
        for move in self:
            move.referral_commission_id = Commission.search([('invoice_id', '=', move.id)], limit=1)

    def _search_referral_commission(self, operator, value):
        ids = self.env['bls.referral.commission'].search([('id', operator, value)]).mapped('invoice_id').ids
        return [('id', 'in', ids)]

    def action_post(self):
        result = super().action_post()
        if result is not False:
            return result
        for invoice in self.filtered(lambda m: m.state == 'posted' and m.move_type == 'out_invoice' and m.referral_id):
            invoice.referral_id.invoice_id = invoice.id
            self.env['bls.referral.commission'].create_from_invoice(invoice)
        return result

    def action_view_referral(self):
        self.ensure_one()
        if not self.referral_id:
            return False
        return {'type': 'ir.actions.act_window', 'name': _('Referral'), 'res_model': 'bls.referral',
                'view_mode': 'form', 'res_id': self.referral_id.id, 'target': 'current'}
