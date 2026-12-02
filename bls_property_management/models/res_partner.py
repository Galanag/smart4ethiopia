from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_property_owner = fields.Boolean('Is Property Owner')
    is_tenant = fields.Boolean('Is Tenant')
    is_buyer = fields.Boolean('Is Buyer')
    is_seller = fields.Boolean('Is Seller')

    property_owned_ids = fields.One2many('bls.property', 'owner_id', string='Properties Owned')
    property_rented_ids = fields.One2many('bls.property', 'tenant_id', string='Properties Rented')
    property_inquiry_ids = fields.One2many('crm.lead', 'partner_id', string='Property Inquiries')

    property_owned_count = fields.Integer(compute='_compute_property_counts')
    property_rented_count = fields.Integer(compute='_compute_property_counts')
    property_inquiry_count = fields.Integer(compute='_compute_property_counts')

    def _compute_property_counts(self):
        for rec in self:
            rec.property_owned_count = len(rec.property_owned_ids)
            rec.property_rented_count = len(rec.property_rented_ids)
            rec.property_inquiry_count = len(rec.property_inquiry_ids)

    def action_view_properties_owned(self):
        self.ensure_one()
        return {
            'name': 'Properties Owned',
            'type': 'ir.actions.act_window',
            'res_model': 'bls.property',
            'view_mode': 'list,form',
            'domain': [('owner_id', '=', self.id)],
            'context': {'default_owner_id': self.id},
        }

    def action_view_properties_rented(self):
        self.ensure_one()
        return {
            'name': 'Properties Rented',
            'type': 'ir.actions.act_window',
            'res_model': 'bls.property',
            'view_mode': 'list,form',
            'domain': [('tenant_id', '=', self.id)],
            'context': {'default_tenant_id': self.id},
        }

    def action_view_property_inquiries(self):
        self.ensure_one()
        return {
            'name': 'Property Inquiries',
            'type': 'ir.actions.act_window',
            'res_model': 'crm.lead',
            'view_mode': 'list,form',
            'domain': [('partner_id', '=', self.id)],
            'context': {'default_partner_id': self.id},
        }
