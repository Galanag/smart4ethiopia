from odoo import api, fields, models, _


class StudentStudent(models.Model):
    _inherit = "student.student"

    bls_folder_id = fields.Many2one("bls.document.folder", string="Document Folder", copy=False)
    bls_document_ids = fields.One2many("bls.document", "student_id", string="Documents")
    bls_document_count = fields.Integer(compute="_compute_bls_document_count")
    referral_id = fields.Many2one("bls.referral", string="Referral", copy=False)
    marketing_campaign_id = fields.Many2one("bls.marketing.campaign", string="Marketing Campaign")
    bls_event_ids = fields.Many2many(
        "bls.event", "bls_event_student_rel", "student_id", "event_id", string="School Events"
    )
    bls_travel_request_ids = fields.Many2many(
        "bls.travel.request", "bls_travel_student_rel", "student_id", "travel_id", string="Trips"
    )
    bls_event_count = fields.Integer(compute="_compute_bls_event_count")
    bls_travel_count = fields.Integer(compute="_compute_bls_travel_count")

    @api.depends("bls_document_ids")
    def _compute_bls_document_count(self):
        for rec in self:
            rec.bls_document_count = self.env["bls.document"].search_count([("student_id", "=", rec.id)])

    @api.depends("bls_event_ids")
    def _compute_bls_event_count(self):
        for rec in self:
            rec.bls_event_count = len(rec.bls_event_ids)

    @api.depends("bls_travel_request_ids")
    def _compute_bls_travel_count(self):
        for rec in self:
            rec.bls_travel_count = len(rec.bls_travel_request_ids)

    def _get_or_create_bls_folder(self):
        self.ensure_one()
        Folder = self.env["bls.document.folder"]
        root = Folder.search([("name", "=", "School360 Students"), ("parent_id", "=", False)], limit=1)
        if not root:
            root = Folder.create({"name": "School360 Students", "company_id": self.company_id.id or self.env.company.id})
        folder_name = f"{self.student_id or self.name or 'Student'} - {self.name or self.id}"
        folder = Folder.search([("name", "=", folder_name), ("parent_id", "=", root.id)], limit=1)
        if not folder:
            folder = Folder.create({
                "name": folder_name,
                "parent_id": root.id,
                "company_id": self.company_id.id or self.env.company.id,
            })
        self.bls_folder_id = folder.id
        return folder

    def action_view_bls_documents(self):
        self.ensure_one()
        folder = self.bls_folder_id or self._get_or_create_bls_folder()
        return {
            "type": "ir.actions.act_window",
            "name": _("Documents"),
            "res_model": "bls.document",
            "view_mode": "list,form",
            "domain": [("student_id", "=", self.id)],
            "context": {
                "default_student_id": self.id,
                "default_folder_id": folder.id,
                "default_related_record": f"student.student,{self.id}",
                "default_company_id": self.company_id.id,
            },
        }

    def action_view_bls_events(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("School Events"),
            "res_model": "bls.event",
            "view_mode": "list,form",
            "domain": [("id", "in", self.bls_event_ids.ids)],
        }

    def action_view_bls_trips(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("School Trips"),
            "res_model": "bls.travel.request",
            "view_mode": "list,form",
            "domain": [("id", "in", self.bls_travel_request_ids.ids)],
        }
