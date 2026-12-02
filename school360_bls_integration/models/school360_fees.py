from odoo import api, fields, models


class School360Fees(models.Model):
    _inherit = "school360.fees"

    referral_id = fields.Many2one("bls.referral", string="Referral")
    referral_commission_id = fields.Many2one("bls.referral.commission", string="Referral Commission")
    referral_discount_amount = fields.Monetary(string="Referral Discount", currency_field="currency_id", default=0.0)

    @api.depends('structure_id.total_amount', 'discount_amount', 'scholarship_amount', 'referral_discount_amount')
    def _compute_total_amount(self):
        for rec in self:
            base = rec.structure_id.total_amount or 0.0
            rec.total_amount = base - (rec.discount_amount or 0.0) - (rec.scholarship_amount or 0.0) - (rec.referral_discount_amount or 0.0)
