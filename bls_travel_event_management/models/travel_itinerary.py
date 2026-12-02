from datetime import datetime, time, timedelta

import pytz

from odoo import api, fields, models
from odoo.exceptions import UserError


class BlsTravelItinerary(models.Model):
    _name = "bls.travel.itinerary"
    _description = "Travel Itinerary"
    _order = "date, sequence, id"

    travel_request_id = fields.Many2one(
        "bls.travel.request",
        required=True,
        ondelete="cascade",
        index=True,
    )
    sequence = fields.Integer(default=10)
    date = fields.Date(required=True)
    start_time = fields.Float(string="Start Time")
    end_time = fields.Float(string="End Time")
    activity = fields.Char(required=True)
    location = fields.Char()
    transportation = fields.Char()
    accommodation = fields.Char()
    responsible_id = fields.Many2one(
        "res.users",
        default=lambda self: self.env.user,
    )
    notes = fields.Text()
    calendar_event_id = fields.Many2one(
        "calendar.event",
        string="Calendar Event",
        copy=False,
        readonly=True,
    )
    company_id = fields.Many2one(
        related="travel_request_id.company_id",
        store=True,
        index=True,
    )

    @api.constrains("start_time", "end_time")
    def _check_times(self):
        for rec in self:
            if rec.start_time and rec.end_time and rec.end_time <= rec.start_time:
                raise UserError("End Time must be later than Start Time.")

    def _local_to_utc_string(self, date_value, float_hour):
        if not date_value:
            return False
        hour = int(float_hour or 0)
        minute = int(round(((float_hour or 0) - hour) * 60))
        if minute >= 60:
            hour += minute // 60
            minute = minute % 60
        hour = min(max(hour, 0), 23)
        minute = min(max(minute, 0), 59)
        local_dt = datetime.combine(date_value, time(hour, minute))
        tz = pytz.timezone(self.env.user.tz or "UTC")
        local_dt = tz.localize(local_dt)
        utc_dt = local_dt.astimezone(pytz.UTC).replace(tzinfo=None)
        return fields.Datetime.to_string(utc_dt)

    def action_create_calendar_event(self):
        self.ensure_one()
        if self.calendar_event_id:
            return self.calendar_event_id.action_open_calendar_event()

        if not self.date or not self.activity:
            raise UserError("Date and Activity are required before creating a calendar event.")

        start = self._local_to_utc_string(self.date, self.start_time)
        end_hour = self.end_time if self.end_time else (self.start_time + 1 if self.start_time else 1)
        stop = self._local_to_utc_string(self.date, end_hour)

        event = self.env["calendar.event"].create({
            "name": self.activity,
            "start": start,
            "stop": stop,
            "location": self.location or False,
            "user_id": self.responsible_id.id or self.env.user.id,
            "partner_ids": [(4, self.travel_request_id.customer_id.id)],
        })
        self.calendar_event_id = event.id
        self.travel_request_id.message_post(
            body=f"Calendar event created for itinerary activity <b>{self.activity}</b>."
        )
        return event.action_open_calendar_event()

    def action_open_calendar_event(self):
        self.ensure_one()
        if not self.calendar_event_id:
            return self.action_create_calendar_event()
        return self.calendar_event_id.action_open_calendar_event()
