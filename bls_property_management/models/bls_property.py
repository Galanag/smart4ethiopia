from odoo import models, fields, api, _

class BlsProperty(models.Model):
    _name = 'bls.property'
    _description = 'Property Master'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Property Name', required=True, tracking=True)
    reference = fields.Char(string='Property Reference', required=True, copy=False, readonly=True, default=lambda self: _('New'))
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    property_type_id = fields.Many2one('bls.property.type', string='Property Type', tracking=True)
    purpose = fields.Selection([('sale', 'Sale'), ('rent', 'Rent'), ('managed', 'Managed Property')], string='Property Purpose', tracking=True)
    status_id = fields.Many2one(
        'bls.property.status', string='Status',
        default=lambda self: self.env.ref('bls_property_management.property_status_available', raise_if_not_found=False),
        tracking=True, group_expand='_read_group_status_ids'
    )
    
    location = fields.Char('Location')
    address = fields.Text('Address')
    owner_id = fields.Many2one('res.partner', string='Owner / Developer', domain=[('is_property_owner', '=', True)], tracking=True)
    agent_id = fields.Many2one('res.users', string='Salesperson / Agent', default=lambda self: self.env.user, tracking=True)
    
    sale_price = fields.Float('Sale Price', tracking=True)
    rental_price = fields.Float('Rental Price', tracking=True)
    area = fields.Float('Area')
    bedrooms = fields.Integer('Bedrooms')
    bathrooms = fields.Integer('Bathrooms')
    description = fields.Text('Description')
    notes = fields.Html('Notes')
    active = fields.Boolean(default=True)

    crm_opportunity_ids = fields.One2many('crm.lead', 'property_id', string='CRM Opportunities')
    crm_opportunity_count = fields.Integer(compute='_compute_crm_opportunity_count')
    requirement_ids = fields.Many2many('bls.property.requirement', 'property_requirement_rel', 'property_id', 'requirement_id', string='Requirements')
    requirement_count = fields.Integer(compute='_compute_requirement_count')
    quotation_ids = fields.One2many('sale.order', 'property_id', string='Quotations')
    quotation_count = fields.Integer(compute='_compute_quotation_count')
    maintenance_ids = fields.One2many('bls.property.maintenance', 'property_id', string='Maintenance')
    maintenance_count = fields.Integer(compute='_compute_maintenance_count')
    tenant_id = fields.Many2one('res.partner', string='Tenant', domain=[('is_tenant', '=', True)])
    
    document_count = fields.Integer(compute='_compute_document_count')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', _('New')) == _('New'):
                vals['reference'] = self.env['ir.sequence'].next_by_code('bls.property') or _('New')
        return super().create(vals_list)

    def _compute_crm_opportunity_count(self):
        for rec in self:
            rec.crm_opportunity_count = len(rec.crm_opportunity_ids)

    @api.model
    def _read_group_status_ids(self, statuses, domain, order=None):
        return self.env['bls.property.status'].search([])

    def _compute_requirement_count(self):
        for rec in self:
            rec.requirement_count = len(rec.requirement_ids)

    def _compute_quotation_count(self):
        for rec in self:
            rec.quotation_count = len(rec.quotation_ids)

    def _compute_maintenance_count(self):
        for rec in self:
            rec.maintenance_count = len(rec.maintenance_ids)

    def _compute_document_count(self):
        for rec in self:
            count = self.env['bls.document'].search_count([('related_record', '=', f'bls.property,{rec.id}')])
            rec.document_count = count

    def action_view_requirements(self):
        self.ensure_one()
        return {
            'name': _('Requirements'),
            'type': 'ir.actions.act_window',
            'res_model': 'bls.property.requirement',
            'view_mode': 'list,form',
            'domain': [('matched_property_ids', 'in', self.id)],
        }

    def action_view_crm_opportunities(self):
        self.ensure_one()
        return {
            'name': _('Opportunities'),
            'type': 'ir.actions.act_window',
            'res_model': 'crm.lead',
            'view_mode': 'list,form',
            'domain': [('property_id', '=', self.id)],
            'context': {'default_property_id': self.id},
        }

    def action_view_quotations(self):
        self.ensure_one()
        return {
            'name': _('Quotations'),
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'view_mode': 'list,form',
            'domain': [('property_id', '=', self.id)],
            'context': {'default_property_id': self.id},
        }

    def action_view_maintenance(self):
        self.ensure_one()
        return {
            'name': _('Maintenance'),
            'type': 'ir.actions.act_window',
            'res_model': 'bls.property.maintenance',
            'view_mode': 'list,form',
            'domain': [('property_id', '=', self.id)],
            'context': {'default_property_id': self.id},
        }

    def action_view_documents(self):
        self.ensure_one()
        return {
            'name': _('Documents'),
            'type': 'ir.actions.act_window',
            'res_model': 'bls.document',
            'view_mode': 'list,form',
            'domain': [('related_record', '=', f'bls.property,{self.id}')],
            'context': {'default_related_record': f'bls.property,{self.id}'},
        }
