from odoo import fields, models


class AcademicTimetable(models.Model):
    _inherit = "school360_academic.timetable"

    property_id = fields.Many2one(
        "bls.property", string="Room / Facility",
        domain="[('is_school_facility', '=', True)]"
    )
