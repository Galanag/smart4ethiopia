from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ExamResult(models.Model):
    _name = "exam.result"
    _inherit = ["school360_base.thread.mixin"]
    _description = "Exam Result"
    _order = "exam_id, student_id"

    student_id = fields.Many2one(
        "student.student",
        string="Student",
        required=True,
        tracking=True,
        index=True,
    )
    exam_id = fields.Many2one(
        "exam.exam",
        string="Exam",
        required=True,
        ondelete="cascade",
        tracking=True,
        index=True,
    )
    marks_obtained = fields.Float(string="Marks Obtained", required=True, tracking=True)
    max_marks = fields.Float(string="Max Marks", default=100.0, required=True)
    grade = fields.Selection(
        [("A", "A"), ("B", "B"), ("C", "C"), ("D", "D"), ("F", "F")],
        string="Grade",
        compute="_compute_grade",
        store=True,
    )
    remarks = fields.Text(string="Remarks")
    company_id = fields.Many2one(
        "res.company",
        string="School",
        related="exam_id.company_id",
        store=True,
        readonly=True,
        index=True,
    )
    academic_year_id = fields.Many2one(
        "school360_base.academic.year",
        string="Academic Year",
        related="exam_id.academic_year_id",
        store=True,
        readonly=True,
    )
    grade_id = fields.Many2one(
        "school360_academic.grade",
        string="Class/Grade",
        related="exam_id.grade_id",
        store=True,
        readonly=True,
    )
    section_id = fields.Many2one(
        "school360_academic.section",
        string="Section",
        related="exam_id.section_id",
        store=True,
        readonly=True,
    )
    subject_id = fields.Many2one(
        "school360_academic.subject",
        string="Subject",
        related="exam_id.subject_id",
        store=True,
        readonly=True,
    )
    active = fields.Boolean(default=True)

    _unique_student_exam = models.Constraint(
        "unique(student_id, exam_id)",
        "This student already has a result for this exam.",
    )

    @api.depends("marks_obtained", "max_marks")
    def _compute_grade(self):
        for rec in self:
            if not rec.max_marks or rec.max_marks <= 0:
                rec.grade = "F"
                continue
            percent = (rec.marks_obtained / rec.max_marks) * 100.0
            if percent >= 90:
                rec.grade = "A"
            elif percent >= 80:
                rec.grade = "B"
            elif percent >= 70:
                rec.grade = "C"
            elif percent >= 60:
                rec.grade = "D"
            else:
                rec.grade = "F"

    @api.constrains("marks_obtained", "max_marks")
    def _check_marks(self):
        for rec in self:
            if rec.max_marks <= 0:
                raise ValidationError(_("Maximum marks must be greater than zero."))
            if rec.marks_obtained < 0:
                raise ValidationError(_("Marks obtained cannot be negative."))
            if rec.marks_obtained > rec.max_marks:
                raise ValidationError(_("Marks obtained cannot exceed maximum marks."))

    @api.constrains("student_id", "exam_id")
    def _check_student_exam_alignment(self):
        for rec in self:
            if not rec.student_id or not rec.exam_id:
                continue
            exam = rec.exam_id
            student = rec.student_id
            if exam.company_id and student.company_id and exam.company_id != student.company_id:
                raise ValidationError(_("Student and exam must belong to the same school/company."))
            if exam.grade_id and student.grade_id and exam.grade_id != student.grade_id:
                raise ValidationError(_("Student grade does not match the exam grade."))
            if exam.section_id and student.section_id and exam.section_id != student.section_id:
                raise ValidationError(_("Student section does not match the exam section."))