from odoo import models, fields

class AccountMove(models.Model):
    _inherit = 'account.move'

    property_id = fields.Many2one('bls.property', string='Property')
    crm_opportunity_id = fields.Many2one('crm.lead', string='Related CRM Opportunity')
