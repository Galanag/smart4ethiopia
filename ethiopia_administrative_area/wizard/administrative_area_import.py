from odoo import fields, models

from ..data_loader import import_administrative_areas


class EthiopiaAdministrativeAreaImportWizard(models.TransientModel):
    _name = "ethiopia.administrative.area.import.wizard"
    _description = "Import Ethiopian Administrative Areas from CSV"

    note = fields.Text(
        string="Import Information",
        readonly=True,
        default=(
            "This action reads data/Ethiopia_AdminBoundaries.csv from the installed module. "
            "Existing CSV records are updated by source hierarchy and code; missing records are created. "
            "Manually created records without source codes are not deleted."
        ),
    )

    def action_import_bundled_csv(self):
        self.ensure_one()
        stats = import_administrative_areas(self.env)
        totals = stats["totals"]
        message = (
            "CSV rows read: %(rows)s. Administrative records available: "
            "%(regions)s Regions, %(zones)s Zones, %(woredas)s Woredas, "
            "%(kebeles)s Kebeles. Newly created: %(created)s. Updated: %(updated)s. "
            "Old starter records archived: %(archived)s."
        ) % {
            "rows": stats["csv_rows"],
            "regions": totals["regions"],
            "zones": totals["zones"],
            "woredas": totals["woredas"],
            "kebeles": totals["kebeles"],
            "created": sum(stats["created"].values()),
            "updated": sum(stats["updated"].values()),
            "archived": sum(stats["archived_legacy"].values()),
        }
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "Ethiopian Administrative Areas",
                "message": message,
                "type": "success",
                "sticky": True,
            },
        }
