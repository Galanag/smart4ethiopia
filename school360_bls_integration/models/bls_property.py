from odoo import fields, models


class BlsProperty(models.Model):
    _inherit = "bls.property"

    is_school_facility = fields.Boolean(string="School Facility")
    facility_type = fields.Selection([
        ("classroom", "Classroom"),
        ("laboratory", "Laboratory"),
        ("dormitory", "Dormitory"),
        ("library", "Library"),
        ("hall", "Hall"),
        ("office", "Office"),
        ("sports", "Sports"),
        ("other", "Other"),
    ], string="Facility Type")
    capacity = fields.Integer(string="Capacity")
    section_ids = fields.One2many("school360_academic.section", "property_id", string="Sections")
