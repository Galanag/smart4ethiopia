from odoo import fields, models


class CrmLead(models.Model):
    _inherit = "crm.lead"

    admission_id = fields.Many2one("student.admission", string="Admission")
    student_id = fields.Many2one("student.student", string="Student")
