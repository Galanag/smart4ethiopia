from odoo import fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    travel_request_id = fields.Many2one(
        "bls.travel.request",
        string="Travel Request",
        readonly=True,
        copy=False,
        index=True,
    )
    event_id = fields.Many2one(
        "bls.event",
        string="Event / Program",
        readonly=True,
        copy=False,
        index=True,
    )

    def action_open_travel_request(self):
        self.ensure_one()
        if not self.travel_request_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "res_model": "bls.travel.request",
            "view_mode": "form",
            "res_id": self.travel_request_id.id,
        }

    def action_open_event(self):
        self.ensure_one()
        if not self.event_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "res_model": "bls.event",
            "view_mode": "form",
            "res_id": self.event_id.id,
        }
