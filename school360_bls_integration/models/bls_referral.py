from odoo import fields, models


class BlsReferral(models.Model):
    _inherit = "bls.referral"

    admission_id = fields.Many2one("student.admission", string="Admission")
    student_id = fields.Many2one("student.student", string="Student")
    school_fee_id = fields.Many2one("school360.fees", string="School Fee")
