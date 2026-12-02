from odoo import fields, models


class BlsMarketingCampaign(models.Model):
    _inherit = "bls.marketing.campaign"

    admission_ids = fields.One2many("student.admission", "marketing_campaign_id", string="Admissions")
    admission_count = fields.Integer(compute="_compute_admission_count")

    def _compute_admission_count(self):
        for rec in self:
            rec.admission_count = len(rec.admission_ids)
