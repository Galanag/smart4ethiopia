from odoo import api, fields, models
from odoo.exceptions import UserError


class BlsEvent(models.Model):
    _name = "bls.event"
    _description = "Event / Program"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "event_date desc, id desc"

    name = fields.Char(
        string="Reference",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: self.env["ir.sequence"].next_by_code("bls.event") or "New",
    )
    event_name = fields.Char(string="Event Name", required=True, tracking=True)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
        tracking=True,
    )
    customer_id = fields.Many2one(
        "res.partner",
        string="Customer / Organizer",
        required=True,
        tracking=True,
        index=True,
    )
    crm_lead_id = fields.Many2one(
        "crm.lead",
        string="CRM Opportunity",
        tracking=True,
        domain="[('company_id', '=', company_id)]",
    )
    event_type_id = fields.Many2one(
        "bls.event.type",
        string="Event Type",
        tracking=True,
        domain="[('company_id', '=', company_id)]",
    )
    event_date = fields.Date(required=True, tracking=True, index=True)
    start_time = fields.Float(string="Start Time")
    end_time = fields.Float(string="End Time")
    venue = fields.Char()
    location = fields.Char()
    responsible_team_id = fields.Many2one("crm.team", string="Responsible Team")
    responsible_id = fields.Many2one(
        "res.users",
        string="Responsible User",
        default=lambda self: self.env.user,
        tracking=True,
    )
    project_id = fields.Many2one(
        "project.project",
        string="Event Project",
        copy=False,
        tracking=True,
    )
    sale_order_id = fields.Many2one(
        "sale.order",
        string="Quotation / Sale",
        copy=False,
        readonly=True,
        tracking=True,
    )
    status = fields.Selection(
        [
            ("inquiry", "Inquiry"),
            ("requirement", "Requirement"),
            ("quoted", "Quoted"),
            ("confirmed", "Confirmed"),
            ("planning", "Planning"),
            ("promotion", "Promotion"),
            ("execution", "Execution"),
            ("completed", "Completion"),
            ("invoiced", "Invoiced"),
            ("paid", "Paid"),
            ("cancelled", "Cancelled"),
        ],
        default="inquiry",
        required=True,
        tracking=True,
        index=True,
    )
    description = fields.Text()
    notes = fields.Text()
    schedule_ids = fields.One2many(
        "bls.event.schedule",
        "event_id",
        string="Event Schedule",
    )
    document_ids = fields.Many2many(
        "ir.attachment",
        "bls_event_attachment_rel",
        "event_id",
        "attachment_id",
        string="Documents",
    )
    invoice_ids = fields.Many2many(
        "account.move",
        compute="_compute_invoice_ids",
        string="Invoices",
    )
    invoice_count = fields.Integer(compute="_compute_invoice_ids")
    task_count = fields.Integer(compute="_compute_task_count")
    schedule_count = fields.Integer(compute="_compute_schedule_count")
    calendar_count = fields.Integer(compute="_compute_schedule_count")
    document_count = fields.Integer(compute="_compute_schedule_count")
    payment_status = fields.Selection(
        [
            ("no_invoice", "No Invoice"),
            ("not_paid", "Not Paid"),
            ("partial", "Partially Paid"),
            ("paid", "Paid"),
            ("reversed", "Reversed"),
        ],
        compute="_compute_payment_status",
        string="Payment Status",
    )

    @api.depends("schedule_ids", "document_ids")
    def _compute_schedule_count(self):
        for rec in self:
            rec.schedule_count = len(rec.schedule_ids)
            rec.calendar_count = len(rec.schedule_ids.mapped("calendar_event_id"))
            rec.document_count = len(rec.document_ids)

    @api.depends("project_id")
    def _compute_task_count(self):
        for rec in self:
            rec.task_count = self.env["project.task"].search_count(
                [("project_id", "=", rec.project_id.id)]
            ) if rec.project_id else 0

    def _compute_invoice_ids(self):
        for rec in self:
            invoices = rec.sale_order_id.invoice_ids.filtered(
                lambda m: m.move_type in ("out_invoice", "out_refund")
            ) if rec.sale_order_id else self.env["account.move"]
            rec.invoice_ids = invoices
            rec.invoice_count = len(invoices)

    @api.depends("sale_order_id.invoice_ids.payment_state", "sale_order_id.invoice_ids.state")
    def _compute_payment_status(self):
        for rec in self:
            invoices = rec.sale_order_id.invoice_ids.filtered(
                lambda m: m.move_type == "out_invoice" and m.state == "posted"
            ) if rec.sale_order_id else self.env["account.move"]
            if not invoices:
                rec.payment_status = "no_invoice"
            elif all(inv.payment_state == "paid" for inv in invoices):
                rec.payment_status = "paid"
            elif any(inv.payment_state == "partial" for inv in invoices):
                rec.payment_status = "partial"
            elif any(inv.payment_state == "reversed" for inv in invoices):
                rec.payment_status = "reversed"
            else:
                rec.payment_status = "not_paid"

    @api.constrains("start_time", "end_time")
    def _check_times(self):
        for rec in self:
            if rec.start_time and rec.end_time and rec.end_time <= rec.start_time:
                raise UserError("End Time must be later than Start Time.")

    @api.onchange("crm_lead_id")
    def _onchange_crm_lead_id(self):
        if self.crm_lead_id:
            self.customer_id = self.crm_lead_id.partner_id
            self.responsible_team_id = self.crm_lead_id.team_id
            self.responsible_id = self.crm_lead_id.user_id
            self.company_id = self.crm_lead_id.company_id

    def _check_company_consistency(self):
        for rec in self:
            if rec.crm_lead_id and rec.crm_lead_id.company_id != rec.company_id:
                raise UserError("CRM Opportunity and Event must belong to the same company.")
            if rec.event_type_id and rec.event_type_id.company_id != rec.company_id:
                raise UserError("Event Type and Event must belong to the same company.")

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._check_company_consistency()
        return records

    def write(self, vals):
        res = super().write(vals)
        self._check_company_consistency()
        return res

    def action_create_quotation(self):
        self.ensure_one()
        if self.sale_order_id:
            return self.action_view_sale_order()
        if not self.customer_id:
            raise UserError("A customer/organizer is required before creating a quotation.")
        vals = {
            "partner_id": self.customer_id.id,
            "company_id": self.company_id.id,
            "origin": self.name,
            "event_id": self.id,
            "opportunity_id": self.crm_lead_id.id or False,
        }
        if self.crm_lead_id:
            vals["user_id"] = self.crm_lead_id.user_id.id or self.env.user.id
        order = self.env["sale.order"].create(vals)
        self.sale_order_id = order.id
        self.status = "quoted"
        self.message_post(body=f"Quotation <b>{order.name}</b> created.")
        return self.action_view_sale_order()

    def action_confirm(self):
        self.ensure_one()
        if self.status != "quoted":
            raise UserError("A quotation must be created before confirming the event.")
        if not self.sale_order_id:
            raise UserError("No quotation is linked to this event.")
        if self.sale_order_id.state in ("draft", "sent"):
            self.sale_order_id.action_confirm()
        self.status = "confirmed"

    def action_create_project(self):
        self.ensure_one()
        if self.project_id:
            return self.action_view_project()
        if self.status not in ("confirmed", "planning"):
            raise UserError("The event must be confirmed before creating its project.")

        project = self.env["project.project"].create({
            "name": f"{self.name} - {self.event_name}",
            "partner_id": self.customer_id.id,
            "company_id": self.company_id.id,
            "user_id": self.responsible_id.id or False,
        })
        self.project_id = project.id
        self.status = "planning"
        self.message_post(body=f"Project <b>{project.display_name}</b> created for event planning.")
        return self.action_view_project()

    def action_start_promotion(self):
        self.ensure_one()
        if self.status not in ("planning", "promotion"):
            raise UserError("Create the event project before moving to promotion.")
        self.status = "promotion"

    def action_start_execution(self):
        self.ensure_one()
        if self.status not in ("planning", "promotion"):
            raise UserError("Event must be in planning or promotion before execution.")
        if not self.schedule_ids:
            raise UserError("Add at least one event schedule line before execution.")
        self.status = "execution"

    def action_complete(self):
        self.ensure_one()
        if self.status != "execution":
            raise UserError("Only an event in execution can be completed.")
        self.status = "completed"

    def action_mark_invoiced(self):
        self.ensure_one()
        if not self.invoice_ids:
            raise UserError("No customer invoice exists for this event.")
        self.status = "invoiced"

    def action_mark_paid(self):
        self.ensure_one()
        if self.payment_status != "paid":
            raise UserError("The linked customer invoice(s) are not fully paid.")
        self.status = "paid"

    def action_cancel(self):
        self.ensure_one()
        if self.status == "paid":
            raise UserError("A paid event cannot be cancelled from this workflow.")
        self.status = "cancelled"

    def action_create_calendar_events(self):
        self.ensure_one()
        for line in self.schedule_ids:
            if not line.calendar_event_id:
                line.action_create_calendar_event()
        return self.action_view_calendar()

    def action_view_crm(self):
        self.ensure_one()
        if not self.crm_lead_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "res_model": "crm.lead",
            "view_mode": "form",
            "res_id": self.crm_lead_id.id,
        }

    def action_view_sale_order(self):
        self.ensure_one()
        if not self.sale_order_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "res_model": "sale.order",
            "view_mode": "form",
            "res_id": self.sale_order_id.id,
        }

    def action_view_project(self):
        self.ensure_one()
        if not self.project_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "res_model": "project.project",
            "view_mode": "form",
            "res_id": self.project_id.id,
        }

    def action_view_tasks(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Event Tasks",
            "res_model": "project.task",
            "view_mode": "list,form,kanban",
            "domain": [("project_id", "=", self.project_id.id)],
            "context": {"default_project_id": self.project_id.id},
        }

    def action_view_schedule(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Event Schedule",
            "res_model": "bls.event.schedule",
            "view_mode": "list,form,calendar",
            "domain": [("event_id", "=", self.id)],
            "context": {"default_event_id": self.id},
        }

    def action_view_calendar(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Event Calendar",
            "res_model": "calendar.event",
            "view_mode": "calendar,list,form",
            "domain": [("id", "in", self.schedule_ids.mapped("calendar_event_id").ids)],
        }

    def action_view_documents(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Documents",
            "res_model": "ir.attachment",
            "view_mode": "list,form",
            "domain": [("id", "in", self.document_ids.ids)],
            "context": {"default_res_model": self._name, "default_res_id": self.id},
        }

    def action_view_invoices(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Invoices",
            "res_model": "account.move",
            "view_mode": "list,form",
            "domain": [("id", "in", self.invoice_ids.ids)],
        }
