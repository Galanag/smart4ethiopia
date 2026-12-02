from odoo import api, models


class AccountPartialReconcile(models.Model):
    _inherit = 'account.partial.reconcile'

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        moves = (records.mapped('debit_move_id.move_id') | records.mapped('credit_move_id.move_id')).filtered(
            lambda m: m.move_type == 'out_invoice' and m.referral_id
        )
        if moves:
            commissions = self.env['bls.referral.commission'].search([('invoice_id', 'in', moves.ids)])
            commissions._update_from_customer_payment()
        return records
