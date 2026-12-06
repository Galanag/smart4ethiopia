from odoo import fields, models


class EthiopiaAdministrativeWoreda(models.Model):
    _name = "ethiopia.administrative.woreda"
    _description = "Ethiopian Administrative Woreda"
    _order = "name"

    _name_zone_unique = models.Constraint(
        "UNIQUE(name, zone_id)",
        "A woreda with this name already exists in the selected zone.",
    )
    _code_unique = models.Constraint(
        "UNIQUE(code)",
        "The internal administrative woreda key must be unique.",
    )

    name = fields.Char(string="Woreda", required=True, index=True)
    code = fields.Char(string="Internal Key", index=True, copy=False, readonly=True)
    source_code = fields.Char(string="Source CSV Code", index=True, readonly=True, copy=False)
    zone_id = fields.Many2one(
        comodel_name="ethiopia.administrative.zone",
        string="Zone",
        required=True,
        ondelete="restrict",
        index=True,
    )
    source_aliases = fields.Text(string="Other Names in Source CSV", readonly=True)
    active = fields.Boolean(default=True)
    kebele_ids = fields.One2many(
        comodel_name="ethiopia.administrative.kebele",
        inverse_name="woreda_id",
        string="Kebeles",
    )
