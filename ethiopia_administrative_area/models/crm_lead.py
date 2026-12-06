from odoo import api, fields, models
from odoo.exceptions import ValidationError


class CrmLead(models.Model):
    _inherit = "crm.lead"

    region_id = fields.Many2one(
        comodel_name="ethiopia.administrative.region",
        string="Region",
        index=True,
    )
    zone_id = fields.Many2one(
        comodel_name="ethiopia.administrative.zone",
        string="Zone",
        index=True,
    )
    woreda_id = fields.Many2one(
        comodel_name="ethiopia.administrative.woreda",
        string="Woreda",
        index=True,
    )
    kebele_id = fields.Many2one(
        comodel_name="ethiopia.administrative.kebele",
        string="Kebele",
        index=True,
    )

    @api.onchange("country_id")
    def _onchange_admin_country_id(self):
        self.region_id = False
        self.zone_id = False
        self.woreda_id = False
        self.kebele_id = False

    @api.onchange("region_id")
    def _onchange_admin_region_id(self):
        self.zone_id = False
        self.woreda_id = False
        self.kebele_id = False

    @api.onchange("zone_id")
    def _onchange_admin_zone_id(self):
        self.woreda_id = False
        self.kebele_id = False

    @api.onchange("woreda_id")
    def _onchange_admin_woreda_id(self):
        self.kebele_id = False

    @api.constrains("country_id", "region_id", "zone_id", "woreda_id", "kebele_id")
    def _check_administrative_area_hierarchy(self):
        for lead in self:
            if lead.region_id and lead.region_id.country_id != lead.country_id:
                raise ValidationError("The selected Region does not belong to the selected Country.")
            if lead.zone_id and lead.zone_id.region_id != lead.region_id:
                raise ValidationError("The selected Zone does not belong to the selected Region.")
            if lead.woreda_id and lead.woreda_id.zone_id != lead.zone_id:
                raise ValidationError("The selected Woreda does not belong to the selected Zone.")
            if lead.kebele_id and lead.kebele_id.woreda_id != lead.woreda_id:
                raise ValidationError("The selected Kebele does not belong to the selected Woreda.")
