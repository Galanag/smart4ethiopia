from odoo import api, fields, models, _


class StudentAdmission(models.Model):
    _inherit = "student.admission"

    bls_folder_id = fields.Many2one("bls.document.folder", string="Document Folder", copy=False)
    bls_document_ids = fields.One2many("bls.document", "admission_id", string="Documents")
    bls_document_count = fields.Integer(compute="_compute_bls_document_count")
    referral_id = fields.Many2one("bls.referral", string="Referral")
    marketing_campaign_id = fields.Many2one("bls.marketing.campaign", string="Marketing Campaign")
    crm_lead_id = fields.Many2one("crm.lead", string="CRM Lead")

    @api.depends("bls_document_ids")
    def _compute_bls_document_count(self):
        for rec in self:
            rec.bls_document_count = self.env["bls.document"].search_count([("admission_id", "=", rec.id)])

    def _get_or_create_bls_folder(self):
        self.ensure_one()
        Folder = self.env["bls.document.folder"]
        root = Folder.search([("name", "=", "School360 Admissions"), ("parent_id", "=", False)], limit=1)
        if not root:
            root = Folder.create({"name": "School360 Admissions", "company_id": self.company_id.id or self.env.company.id})
        folder_name = self.name or self.student_name or f"Admission-{self.id}"
        folder = Folder.search([("name", "=", folder_name), ("parent_id", "=", root.id)], limit=1)
        if not folder:
            folder = Folder.create({
                "name": folder_name,
                "parent_id": root.id,
                "company_id": self.company_id.id or self.env.company.id,
            })
        self.bls_folder_id = folder.id
        return folder

    def action_accept(self):
        res = super().action_accept()
        for rec in self:
            folder = rec._get_or_create_bls_folder()
            # link student by admission external ID when possible
            student = self.env["student.student"].search([("student_id", "=", rec.student_id)], limit=1) if rec.student_id else False
            if student and not student.bls_folder_id:
                student.bls_folder_id = folder.id
        return res

    def action_view_bls_documents(self):
        self.ensure_one()
        folder = self.bls_folder_id or self._get_or_create_bls_folder()
        return {
            "type": "ir.actions.act_window",
            "name": _("Admission Documents"),
            "res_model": "bls.document",
            "view_mode": "list,form",
            "domain": [("admission_id", "=", self.id)],
            "context": {
                "default_admission_id": self.id,
                "default_folder_id": folder.id,
                "default_related_record": f"student.admission,{self.id}",
                "default_company_id": self.company_id.id,
            },
        }
