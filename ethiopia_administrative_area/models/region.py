from odoo import fields, models


class EthiopiaAdministrativeRegion(models.Model):
    _name = "ethiopia.administrative.region"
    _description = "Ethiopian Administrative Region"
    _order = "name"

    _name_country_unique = models.Constraint(
        "UNIQUE(name, country_id)",
        "A region with this name already exists for this country.",
    )
    _code_unique = models.Constraint(
        "UNIQUE(code)",
        "The internal administrative region key must be unique.",
    )

    name = fields.Char(string="Region", required=True, index=True)
    code = fields.Char(string="Internal Key", index=True, copy=False, readonly=True)
    source_code = fields.Char(string="Source CSV Code", index=True, readonly=True, copy=False)
    country_id = fields.Many2one(
        comodel_name="res.country",
        string="Country",
        required=True,
        ondelete="restrict",
        index=True,
        default=lambda self: self.env["res.country"].search([("code", "=", "ET")], limit=1),
    )
    source_aliases = fields.Text(string="Other Names in Source CSV", readonly=True)
    active = fields.Boolean(default=True)
    zone_ids = fields.One2many(
        comodel_name="ethiopia.administrative.zone",
        inverse_name="region_id",
        string="Zones",
    )
