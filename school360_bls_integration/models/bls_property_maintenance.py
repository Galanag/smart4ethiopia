from odoo import fields, models


class BlsPropertyMaintenance(models.Model):
    _inherit = "bls.property.maintenance"

    section_id = fields.Many2one("school360_academic.section", string="Section")
    timetable_id = fields.Many2one("school360_academic.timetable", string="Timetable Slot")
