from odoo import models, fields, api, _

class CrmLead(models.Model):
    _inherit = 'crm.lead'

    inquiry_type = fields.Selection([('buy', 'Buy'), ('rent', 'Rent'), ('sell', 'Sell'), ('let', 'Let')], string='Inquiry Type')
    buyer_seller_rental = fields.Selection([('buyer', 'Buyer'), ('seller', 'Seller'), ('tenant', 'Tenant'), ('landlord', 'Landlord')], string='Role')
    
    requirement_id = fields.Many2one('bls.property.requirement', string='Property Requirement')
    matched_property_ids = fields.Many2many('bls.property', 'crm_matched_property_rel', 'lead_id', 'property_id', string='Matched Properties')
    property_id = fields.Many2one('bls.property', string='Related Property')
    property_owner_id = fields.Many2one('res.partner', string='Property Owner', related='property_id.owner_id')
    
    budget = fields.Float('Budget')
    preferred_location = fields.Char('Preferred Location')

    document_count = fields.Integer(compute='_compute_document_count')

    def _compute_document_count(self):
        for rec in self:
            count = self.env['bls.document'].search_count([('related_record', '=', f'crm.lead,{rec.id}')])
            rec.document_count = count

    def action_view_documents(self):
        self.ensure_one()
        return {
            'name': _('Documents'),
            'type': 'ir.actions.act_window',
            'res_model': 'bls.document',
            'view_mode': 'list,form',
            'domain': [('related_record', '=', f'crm.lead,{self.id}')],
            'context': {'default_related_record': f'crm.lead,{self.id}'},
        }

    def action_view_requirement(self):
        self.ensure_one()
        if not self.requirement_id:
            requirement = self.env['bls.property.requirement'].create({
                'customer_id': self.partner_id.id,
                'crm_opportunity_id': self.id,
                'requirement_type': 'buy' if self.inquiry_type == 'buy' else 'rent',
                'preferred_location': self.preferred_location,
                'max_price': self.budget,
                'company_id': self.company_id.id,
            })
            self.requirement_id = requirement.id
        
        return {
            'name': _('Requirement'),
            'type': 'ir.actions.act_window',
            'res_model': 'bls.property.requirement',
            'view_mode': 'form',
            'res_id': self.requirement_id.id,
        }

    def action_view_property(self):
        self.ensure_one()
        if not self.property_id:
            return
        return {
            'name': _('Property'),
            'type': 'ir.actions.act_window',
            'res_model': 'bls.property',
            'view_mode': 'form',
            'res_id': self.property_id.id,
        }

    def action_view_matched_properties(self):
        self.ensure_one()
        return {
            'name': _('Matched Properties'),
            'type': 'ir.actions.act_window',
            'res_model': 'bls.property',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.matched_property_ids.ids)],
        }

    def action_sale_quotations_new(self):
        action = super().action_sale_quotations_new()
        if 'context' in action:
            action['context']['default_property_id'] = self.property_id.id
            action['context']['default_requirement_id'] = self.requirement_id.id
            action['context']['default_crm_opportunity_id'] = self.id
        return action
