from odoo import fields, models


class EthiopiaAdministrativeZone(models.Model):
    _name = "ethiopia.administrative.zone"
    _description = "Ethiopian Administrative Zone"
    _order = "name"

    _name_region_unique = models.Constraint(
        "UNIQUE(name, region_id)",
        "A zone with this name already exists in the selected region.",
    )
    _code_unique = models.Constraint(
        "UNIQUE(code)",
        "The internal administrative zone key must be unique.",
    )

    name = fields.Char(string="Zone", required=True, index=True)
    code = fields.Char(string="Internal Key", index=True, copy=False, readonly=True)
    source_code = fields.Char(string="Source CSV Code", index=True, readonly=True, copy=False)
    region_id = fields.Many2one(
        comodel_name="ethiopia.administrative.region",
        string="Region",
        required=True,
        ondelete="restrict",
        index=True,
    )
    source_aliases = fields.Text(string="Other Names in Source CSV", readonly=True)
    active = fields.Boolean(default=True)
    woreda_ids = fields.One2many(
        comodel_name="ethiopia.administrative.woreda",
        inverse_name="zone_id",
        string="Woredas",
    )
