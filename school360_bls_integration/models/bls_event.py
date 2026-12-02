from odoo import api, fields, models


class BlsEvent(models.Model):
    _inherit = "bls.event"

    is_school_event = fields.Boolean(string="School Event")
    academic_year_id = fields.Many2one("school360_base.academic.year", string="Academic Year")
    grade_id = fields.Many2one("school360_academic.grade", string="Grade")
    section_id = fields.Many2one("school360_academic.section", string="Section")
    student_ids = fields.Many2many(
        "student.student", "bls_event_student_rel", "event_id", "student_id", string="Students"
    )
    student_count = fields.Integer(compute="_compute_student_count")

    @api.depends("student_ids")
    def _compute_student_count(self):
        for rec in self:
            rec.student_count = len(rec.student_ids)

    def action_add_section_students(self):
        for rec in self.filtered(lambda r: r.section_id):
            students = self.env["student.student"].search([
                ("section_id", "=", rec.section_id.id),
                ("status", "=", "active"),
            ])
            rec.student_ids = [(4, sid) for sid in students.ids]
