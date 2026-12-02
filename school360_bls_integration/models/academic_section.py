from odoo import api, fields, models, _


class AcademicSection(models.Model):
    _inherit = "school360_academic.section"

    property_id = fields.Many2one(
        "bls.property", string="Classroom / Facility",
        domain="[('is_school_facility', '=', True)]"
    )
    maintenance_request_ids = fields.One2many("bls.property.maintenance", "section_id", string="Maintenance Requests")
    maintenance_count = fields.Integer(compute="_compute_maintenance_count")

    @api.depends("maintenance_request_ids")
    def _compute_maintenance_count(self):
        for rec in self:
            rec.maintenance_count = len(rec.maintenance_request_ids)

    def action_view_maintenance(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Maintenance Requests"),
            "res_model": "bls.property.maintenance",
            "view_mode": "list,form",
            "domain": [("section_id", "=", self.id)],
            "context": {
                "default_section_id": self.id,
                "default_property_id": self.property_id.id,
                "default_company_id": self.company_id.id,
            },
        }
