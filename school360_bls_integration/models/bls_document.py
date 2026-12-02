from odoo import fields, models


class BlsDocument(models.Model):
    _inherit = "bls.document"

    student_id = fields.Many2one("student.student", string="Student", index=True, tracking=True)
    admission_id = fields.Many2one("student.admission", string="Admission", index=True, tracking=True)
    exam_id = fields.Many2one("exam.exam", string="Exam", index=True, tracking=True)
    fee_id = fields.Many2one("school360.fees", string="Fee Record", index=True, tracking=True)
