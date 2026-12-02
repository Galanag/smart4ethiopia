from odoo import models, fields, api, _

class BlsPropertyRequirement(models.Model):
    _name = 'bls.property.requirement'
    _description = 'Property Requirement'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Reference', required=True, copy=False, readonly=True, default=lambda self: _('New'))
    customer_id = fields.Many2one('res.partner', 'Customer', required=True, tracking=True)
    crm_opportunity_id = fields.Many2one('crm.lead', 'CRM Opportunity')
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company)
    
    requirement_type = fields.Selection([('buy', 'Buy'), ('rent', 'Rent')], string='Requirement Type', tracking=True)
    property_type_id = fields.Many2one('bls.property.type', 'Property Type')
    preferred_location = fields.Char('Preferred Location')
    
    min_price = fields.Float('Minimum Price')
    max_price = fields.Float('Maximum Price')
    bedrooms = fields.Integer('Bedrooms')
    bathrooms = fields.Integer('Bathrooms')
    min_area = fields.Float('Minimum Area')
    
    notes = fields.Text('Notes')
    status = fields.Selection([('open', 'Open'), ('matched', 'Matched'), ('closed', 'Closed')], default='open', tracking=True)
    
    matched_property_ids = fields.Many2many('bls.property', 'property_requirement_rel', 'requirement_id', 'property_id', string='Matched Properties')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('bls.property.requirement') or _('New')
        return super().create(vals_list)

    def action_find_matching_properties(self):
        self.ensure_one()
        domain = [('company_id', '=', self.company_id.id)]
        
        if self.requirement_type == 'buy':
            domain.append(('purpose', 'in', ['sale']))
            if self.min_price > 0:
                domain.append(('sale_price', '>=', self.min_price))
            if self.max_price > 0:
                domain.append(('sale_price', '<=', self.max_price))
        elif self.requirement_type == 'rent':
            domain.append(('purpose', 'in', ['rent']))
            if self.min_price > 0:
                domain.append(('rental_price', '>=', self.min_price))
            if self.max_price > 0:
                domain.append(('rental_price', '<=', self.max_price))

        if self.property_type_id:
            domain.append(('property_type_id', '=', self.property_type_id.id))
        
        # Simple location matching (contains)
        if self.preferred_location:
            domain.append(('location', 'ilike', self.preferred_location))
            
        domain.append(('status_id.code', '=', 'available'))

        properties = self.env['bls.property'].search(domain)
        self.matched_property_ids = [(6, 0, properties.ids)]
        
        return {
            'name': _('Matched Properties'),
            'type': 'ir.actions.act_window',
            'res_model': 'bls.property',
            'view_mode': 'list,form',
            'domain': [('id', 'in', properties.ids)],
        }
