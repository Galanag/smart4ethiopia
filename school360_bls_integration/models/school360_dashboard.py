from odoo import api, models


class School360Dashboard(models.Model):
    _inherit = "school360.dashboard"

    @api.model
    def get_all_stats(self, filters=None):
        stats = super().get_all_stats(filters=filters)
        domain = [("company_id", "in", self.env.companies.ids)]
        stats["bls"] = {
            "active_documents": self.env["bls.document"].search_count(domain + [("status", "in", ["draft", "active", "approved"])]),
            "campus_properties": self.env["bls.property"].search_count(domain + [("is_school_facility", "=", True)]),
            "open_maintenance": self.env["bls.property.maintenance"].search_count(domain + [("status", "not in", ["done", "cancelled"])]),
            "admission_referrals": self.env["bls.referral"].search_count(domain),
            "marketing_campaigns": self.env["bls.marketing.campaign"].search_count(domain + [("state", "in", ["planned", "running"])]),
            "upcoming_events": self.env["bls.event"].search_count(domain + [("status", "not in", ["completed", "cancelled", "paid"])]),
        }
        return stats
