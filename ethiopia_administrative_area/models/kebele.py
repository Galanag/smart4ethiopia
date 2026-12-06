from odoo import fields, models


class EthiopiaAdministrativeKebele(models.Model):
    _name = "ethiopia.administrative.kebele"
    _description = "Ethiopian Administrative Kebele"
    _order = "name"

    _name_woreda_unique = models.Constraint(
        "UNIQUE(name, woreda_id)",
        "A kebele with this name already exists in the selected woreda.",
    )
    _code_unique = models.Constraint(
        "UNIQUE(code)",
        "The internal administrative kebele key must be unique.",
    )

    name = fields.Char(string="Kebele", required=True, index=True)
    code = fields.Char(string="Internal Key", index=True, copy=False, readonly=True)
    source_code = fields.Char(string="Source CSV Code", index=True, readonly=True, copy=False)
    woreda_id = fields.Many2one(
        comodel_name="ethiopia.administrative.woreda",
        string="Woreda",
        required=True,
        ondelete="restrict",
        index=True,
    )
    source_aliases = fields.Text(string="Other Names in Source CSV", readonly=True)
    active = fields.Boolean(default=True)
