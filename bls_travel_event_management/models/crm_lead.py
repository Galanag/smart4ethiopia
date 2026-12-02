from odoo import api, fields, models


class CrmLead(models.Model):
    _inherit = "crm.lead"

    travel_request_id = fields.Many2one(
        "bls.travel.request",
        string="Travel Request",
        tracking=True,
    )
    travel_service_id = fields.Many2one(
        "bls.travel.service",
        string="Travel Service",
        tracking=True,
    )
    travel_destination = fields.Char(string="Destination", tracking=True)
    travel_departure_date = fields.Date(string="Travel Departure", tracking=True)
    travel_return_date = fields.Date(string="Travel Return", tracking=True)
    event_id = fields.Many2one(
        "bls.event",
        string="Event / Program",
        tracking=True,
    )
    travel_request_count = fields.Integer(compute="_compute_bls_counts")
    event_count = fields.Integer(compute="_compute_bls_counts")

    @api.depends("travel_request_id", "event_id")
    def _compute_bls_counts(self):
        for lead in self:
            lead.travel_request_count = 1 if lead.travel_request_id else 0
            lead.event_count = 1 if lead.event_id else 0

    def action_create_travel_request(self):
        self.ensure_one()
        if self.travel_request_id:
            return self.travel_request_id.action_view_crm()

        request = self.env["bls.travel.request"].create({
            "customer_id": self.partner_id.id or False,
            "company_id": self.company_id.id,
            "crm_lead_id": self.id,
            "travel_service_id": self.travel_service_id.id or False,
            "destination": self.travel_destination,
            "departure_date": self.travel_departure_date,
            "return_date": self.travel_return_date,
            "responsible_id": self.user_id.id or self.env.user.id,
        })
        self.travel_request_id = request.id
        return {
            "type": "ir.actions.act_window",
            "res_model": "bls.travel.request",
            "view_mode": "form",
            "res_id": request.id,
        }

    def action_create_event(self):
        self.ensure_one()
        if self.event_id:
            return {
                "type": "ir.actions.act_window",
                "res_model": "bls.event",
                "view_mode": "form",
                "res_id": self.event_id.id,
            }

        event = self.env["bls.event"].create({
            "event_name": self.name,
            "company_id": self.company_id.id,
            "customer_id": self.partner_id.id or False,
            "crm_lead_id": self.id,
            "responsible_team_id": self.team_id.id or False,
            "responsible_id": self.user_id.id or self.env.user.id,
            "event_date": fields.Date.context_today(self),
        })
        self.event_id = event.id
        return {
            "type": "ir.actions.act_window",
            "res_model": "bls.event",
            "view_mode": "form",
            "res_id": event.id,
        }

    def action_view_travel_request(self):
        self.ensure_one()
        if not self.travel_request_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "res_model": "bls.travel.request",
            "view_mode": "form",
            "res_id": self.travel_request_id.id,
        }

    def action_view_event(self):
        self.ensure_one()
        if not self.event_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "res_model": "bls.event",
            "view_mode": "form",
            "res_id": self.event_id.id,
        }
