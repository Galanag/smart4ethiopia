from odoo import models, fields

class ProjectTask(models.Model):
    _inherit = 'project.task'

    maintenance_id = fields.Many2one('bls.property.maintenance', string='Maintenance Request')
