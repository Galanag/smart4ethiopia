from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    travel_request_id = fields.Many2one(
        "bls.travel.request",
        string="Travel Request",
        readonly=True,
        copy=False,
        tracking=True,
    )
    event_id = fields.Many2one(
        "bls.event",
        string="Event / Program",
        readonly=True,
        copy=False,
        tracking=True,
    )
    travel_service_id = fields.Many2one(
        "bls.travel.service",
        string="Travel Service",
        related="travel_request_id.travel_service_id",
        store=True,
        readonly=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            opportunity_id = vals.get("opportunity_id")
            if opportunity_id:
                lead = self.env["crm.lead"].browse(opportunity_id).exists()
                if lead:
                    if lead.travel_request_id and not vals.get("travel_request_id"):
                        vals["travel_request_id"] = lead.travel_request_id.id
                    if lead.event_id and not vals.get("event_id"):
                        vals["event_id"] = lead.event_id.id
        orders = super().create(vals_list)
        for order in orders:
            if order.travel_request_id and order.travel_request_id.sale_order_id != order:
                order.travel_request_id.sale_order_id = order.id
            if order.event_id and order.event_id.sale_order_id != order:
                order.event_id.sale_order_id = order.id
        return orders

    def action_open_travel_request(self):
        self.ensure_one()
        if not self.travel_request_id:
            return False
        return self.travel_request_id.action_view_sale_order()

    def action_open_event(self):
        self.ensure_one()
        if not self.event_id:
            return False
        return self.event_id.action_view_sale_order()

    def _prepare_invoice(self):
        invoice_vals = super()._prepare_invoice()
        if self.travel_request_id:
            invoice_vals["travel_request_id"] = self.travel_request_id.id
        if self.event_id:
            invoice_vals["event_id"] = self.event_id.id
        return invoice_vals
