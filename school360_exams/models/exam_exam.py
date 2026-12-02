from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ExamExam(models.Model):
    _name = "exam.exam"
    _description = "Exam"
    _inherit = ["school360_base.thread.mixin"]
    _order = "exam_date desc, id desc"

    name = fields.Char(string="Exam Name", required=True, tracking=True)
    exam_type = fields.Selection(
        [
            ("midterm", "Midterm"),
            ("final", "Final"),
            ("semester", "Semester"),
            ("custom", "Custom"),
        ],
        string="Exam Type",
        required=True,
        tracking=True,
    )
    academic_year_id = fields.Many2one(
        "school360_base.academic.year",
        string="Academic Year",
        required=True,
        tracking=True,
    )
    grade_id = fields.Many2one(
        "school360_academic.grade",
        string="Grade",
        required=True,
        tracking=True,
    )
    section_id = fields.Many2one(
        "school360_academic.section",
        string="Section",
        tracking=True,
    )
    subject_id = fields.Many2one(
        "school360_academic.subject",
        string="Subject",
        tracking=True,
    )
    result_ids = fields.One2many(
        "exam.result",
        "exam_id",
        string="Student Results",
    )
    exam_date = fields.Date(string="Exam Date", required=True, tracking=True)
    company_id = fields.Many2one(
        "res.company",
        string="School",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    active = fields.Boolean(default=True)
    notes = fields.Text(string="Notes")

    @api.constrains("exam_date", "academic_year_id")
    def _check_exam_date(self):
        for rec in self:
            year = rec.academic_year_id
            if year and rec.exam_date and year.start_date and year.end_date:
                if rec.exam_date < year.start_date or rec.exam_date > year.end_date:
                    raise ValidationError(_("Exam date must be within the academic year."))

    @api.constrains("section_id", "grade_id")
    def _check_section_grade(self):
        for rec in self:
            if rec.section_id and rec.grade_id and rec.section_id.grade_id != rec.grade_id:
                raise ValidationError(_("Selected section does not belong to the selected grade."))

    @api.constrains("subject_id", "grade_id")
    def _check_subject_grade(self):
        for rec in self:
            if rec.subject_id and rec.grade_id and rec.subject_id.grade_id and rec.subject_id.grade_id != rec.grade_id:
                raise ValidationError(_("Selected subject does not belong to the selected grade."))