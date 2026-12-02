from odoo import models, fields

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    property_id = fields.Many2one('bls.property', string='Property')
    requirement_id = fields.Many2one('bls.property.requirement', string='Property Requirement')
    crm_opportunity_id = fields.Many2one('crm.lead', string='CRM Opportunity')

    document_count = fields.Integer(compute='_compute_document_count')

    def _compute_document_count(self):
        for rec in self:
            count = self.env['bls.document'].search_count([('related_record', '=', f'sale.order,{rec.id}')])
            rec.document_count = count

    def action_view_documents(self):
        self.ensure_one()
        return {
            'name': 'Documents',
            'type': 'ir.actions.act_window',
            'res_model': 'bls.document',
            'view_mode': 'list,form',
            'domain': [('related_record', '=', f'sale.order,{self.id}')],
            'context': {'default_related_record': f'sale.order,{self.id}'},
        }

    def _prepare_invoice(self):
        invoice_vals = super()._prepare_invoice()
        invoice_vals.update({
            'property_id': self.property_id.id,
            'crm_opportunity_id': self.crm_opportunity_id.id,
        })
        return invoice_vals
