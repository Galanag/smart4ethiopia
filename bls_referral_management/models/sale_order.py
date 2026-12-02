from odoo import api, fields, models, _


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    referral_id = fields.Many2one('bls.referral', string='Referral', readonly=True, copy=False, tracking=True,
                                  check_company=True)
    referrer_id = fields.Many2one('res.partner', string='Referrer', readonly=True, copy=False, tracking=True,
                                  check_company=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            opportunity_id = vals.get('opportunity_id')
            if opportunity_id:
                lead = self.env['crm.lead'].browse(opportunity_id)
                if lead.exists() and lead.referral_id:
                    vals['referral_id'] = lead.referral_id.id
                    vals['referrer_id'] = lead.referrer_id.id or lead.referral_id.referrer_id.id
        orders = super().create(vals_list)
        for order in orders:
            if order.referral_id:
                order.referral_id.write({'sale_order_id': order.id, 'customer_id': order.partner_id.id})
        return orders

    def action_view_referral(self):
        self.ensure_one()
        if not self.referral_id:
            return False
        return {'type': 'ir.actions.act_window', 'name': _('Referral'), 'res_model': 'bls.referral',
                'view_mode': 'form', 'res_id': self.referral_id.id, 'target': 'current'}

    def _prepare_invoice(self):
        vals = super()._prepare_invoice()
        if self.referral_id:
            vals.update({'referral_id': self.referral_id.id, 'referrer_id': self.referrer_id.id})
        return vals
