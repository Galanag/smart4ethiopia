from odoo import models


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    def write(self, vals):
        result = super().write(vals)
        if any(key in vals for key in ('state', 'move_id')):
            self._sync_referral_commissions()
        return result

    def _sync_referral_commissions(self):
        invoices = self.mapped('reconciled_invoice_ids').filtered(
            lambda m: m.move_type == 'out_invoice' and m.referral_id
        )
        if not invoices:
            return
        commissions = self.env['bls.referral.commission'].search([('invoice_id', 'in', invoices.ids)])
        commissions._update_from_customer_payment()
