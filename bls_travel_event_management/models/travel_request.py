from odoo import api, fields, models, _
from odoo.exceptions import UserError


class BlsTravelRequest(models.Model):
    _name = "bls.travel.request"
    _description = "Travel Request"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc"

    name = fields.Char(
        string="Reference",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: self.env["ir.sequence"].next_by_code("bls.travel.request") or "New",
    )
    customer_id = fields.Many2one(
        "res.partner",
        required=True,
        tracking=True,
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
        tracking=True,
    )
    crm_lead_id = fields.Many2one(
        "crm.lead",
        string="CRM Opportunity",
        tracking=True,
        index=True,
        domain="[('company_id', '=', company_id)]",
    )
    travel_service_id = fields.Many2one(
        "bls.travel.service",
        tracking=True,
        domain="[('company_id', '=', company_id)]",
    )
    travel_type = fields.Selection(
        [
            ("domestic", "Domestic"),
            ("international", "International"),
            ("group", "Group"),
            ("individual", "Individual"),
        ],
        tracking=True,
    )
    destination = fields.Char(tracking=True)
    departure_date = fields.Date(tracking=True)
    return_date = fields.Date(tracking=True)
    traveler_count = fields.Integer(string="Number of Travelers", default=1, aggregator='sum')
    requirements = fields.Text()
    sale_order_id = fields.Many2one(
        "sale.order",
        string="Quotation / Sale",
        copy=False,
        readonly=True,
        tracking=True,
    )
    responsible_id = fields.Many2one(
        "res.users",
        string="Responsible",
        default=lambda self: self.env.user,
        tracking=True,
    )
    status = fields.Selection(
        [
            ("inquiry", "Inquiry"),
            ("requirement_confirmed", "Requirement Confirmed"),
            ("quoted", "Quoted"),
            ("confirmed", "Confirmed"),
            ("scheduled", "Scheduled"),
            ("in_service", "In Service"),
            ("completed", "Completed"),
            ("cancelled", "Cancelled"),
        ],
        default="inquiry",
        required=True,
        tracking=True,
        index=True,
    )
    notes = fields.Text()
    itinerary_ids = fields.One2many(
        "bls.travel.itinerary",
        "travel_request_id",
        string="Itinerary",
    )
    document_ids = fields.Many2many(
        "ir.attachment",
        "bls_travel_request_attachment_rel",
        "travel_request_id",
        "attachment_id",
        string="Documents",
        help="Generic Odoo attachment bridge. If your bls_document_management module exists, it can be connected here without duplicating document storage.",
    )
    invoice_ids = fields.Many2many(
        "account.move",
        compute="_compute_invoice_ids",
        string="Invoices",
    )
    invoice_count = fields.Integer(compute="_compute_invoice_ids")
    itinerary_count = fields.Integer(compute="_compute_counts")
    calendar_count = fields.Integer(compute="_compute_counts")
    document_count = fields.Integer(compute="_compute_counts")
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
    sale_state = fields.Selection(
        related="sale_order_id.state",
        string="Sale Status",
        readonly=True,
    )

    _constraints = [
        models.Constraint(
            'CHECK(traveler_count > 0)',
            'Number of travelers must be greater than zero.',
        ),
    ]

    @api.depends("itinerary_ids", "document_ids")
    def _compute_counts(self):
        for rec in self:
            rec.itinerary_count = len(rec.itinerary_ids)
            rec.calendar_count = len(rec.itinerary_ids.mapped("calendar_event_id"))
            rec.document_count = len(rec.document_ids)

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

    @api.constrains("departure_date", "return_date")
    def _check_dates(self):
        for rec in self:
            if rec.departure_date and rec.return_date and rec.return_date < rec.departure_date:
                raise UserError("Return Date cannot be before Departure Date.")

    @api.onchange("crm_lead_id")
    def _onchange_crm_lead_id(self):
        if self.crm_lead_id:
            lead = self.crm_lead_id
            self.customer_id = lead.partner_id
            self.destination = lead.travel_destination
            self.departure_date = lead.travel_departure_date
            self.return_date = lead.travel_return_date
            self.travel_service_id = lead.travel_service_id

    def _check_company_consistency(self):
        for rec in self:
            if rec.crm_lead_id and rec.crm_lead_id.company_id != rec.company_id:
                raise UserError("CRM Opportunity and Travel Request must belong to the same company.")
            if rec.travel_service_id and rec.travel_service_id.company_id != rec.company_id:
                raise UserError("Travel Service and Travel Request must belong to the same company.")

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._check_company_consistency()
        return records

    def write(self, vals):
        res = super().write(vals)
        self._check_company_consistency()
        return res

    def action_confirm_requirements(self):
        for rec in self:
            if rec.status not in ("inquiry",):
                continue
            rec.status = "requirement_confirmed"
        return True

    def action_create_quotation(self):
        self.ensure_one()
        if self.sale_order_id:
            return self.action_view_sale_order()
        if not self.customer_id:
            raise UserError("A customer is required before creating a quotation.")

        vals = {
            "partner_id": self.customer_id.id,
            "company_id": self.company_id.id,
            "origin": self.name,
            "travel_request_id": self.id,
            "opportunity_id": self.crm_lead_id.id or False,
        }
        if self.crm_lead_id:
            vals["user_id"] = self.crm_lead_id.user_id.id or self.env.user.id

        order = self.env["sale.order"].create(vals)

        if self.travel_service_id and self.travel_service_id.product_id:
            product = self.travel_service_id.product_id
            order.order_line = [(0, 0, {
                "product_id": product.id,
                "product_uom_qty": self.traveler_count or 1,
                "name": product.get_product_multiline_description_sale() or product.display_name,
            })]

        self.sale_order_id = order.id
        self.status = "quoted"
        self.message_post(body=f"Quotation <b>{order.name}</b> created.")
        return self.action_view_sale_order()

    def action_confirm(self):
        self.ensure_one()
        if self.status != "quoted":
            raise UserError("A quotation must be created before the travel request is confirmed.")
        if not self.sale_order_id:
            raise UserError("No quotation is linked to this travel request.")
        if self.sale_order_id.state in ("draft", "sent"):
            self.sale_order_id.action_confirm()
        self.status = "confirmed"
        return True

    def action_schedule(self):
        for rec in self:
            if rec.status not in ("confirmed", "scheduled"):
                raise UserError("Only confirmed travel requests can be scheduled.")
            if not rec.itinerary_ids:
                raise UserError("Add at least one itinerary line before scheduling.")
            rec.status = "scheduled"
        return True

    def action_start_service(self):
        self.ensure_one()
        if self.status != "scheduled":
            raise UserError("Travel request must be scheduled before service starts.")
        self.status = "in_service"

    def action_complete(self):
        self.ensure_one()
        if self.status not in ("in_service", "scheduled"):
            raise UserError("Only scheduled or in-service travel requests can be completed.")
        self.status = "completed"

    def action_cancel(self):
        for rec in self:
            if rec.status == "completed":
                raise UserError("Completed travel requests cannot be cancelled.")
            rec.status = "cancelled"

    def action_reset_to_inquiry(self):
        self.ensure_one()
        self.status = "inquiry"

    def action_view_sale_order(self):
        self.ensure_one()
        if not self.sale_order_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "name": "Quotation / Sale",
            "res_model": "sale.order",
            "view_mode": "form",
            "res_id": self.sale_order_id.id,
        }

    def action_view_crm(self):
        self.ensure_one()
        if not self.crm_lead_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "name": "CRM Opportunity",
            "res_model": "crm.lead",
            "view_mode": "form",
            "res_id": self.crm_lead_id.id,
        }

    def action_view_itinerary(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Itinerary",
            "res_model": "bls.travel.itinerary",
            "view_mode": "list,form,calendar",
            "domain": [("travel_request_id", "=", self.id)],
            "context": {"default_travel_request_id": self.id},
        }

    def action_view_calendar(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Travel Calendar",
            "res_model": "calendar.event",
            "view_mode": "calendar,list,form",
            "domain": [
                ("id", "in", self.itinerary_ids.mapped("calendar_event_id").ids)
            ],
        }

    def action_view_documents(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Documents",
            "res_model": "ir.attachment",
            "view_mode": "list,form",
            "domain": [
                ("id", "in", self.document_ids.ids),
            ],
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

    def action_open_customer(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "res.partner",
            "view_mode": "form",
            "res_id": self.customer_id.id,
        }

    def action_create_calendar_events(self):
        self.ensure_one()
        for line in self.itinerary_ids:
            if not line.calendar_event_id:
                line.action_create_calendar_event()
        return self.action_view_calendar()
