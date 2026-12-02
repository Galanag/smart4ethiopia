from odoo import models, fields, api, _

class BlsPropertyMaintenance(models.Model):
    _name = 'bls.property.maintenance'
    _description = 'Property Maintenance'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Reference', required=True, copy=False, readonly=True, default=lambda self: _('New'))
    property_id = fields.Many2one('bls.property', 'Property', required=True, tracking=True)
    tenant_id = fields.Many2one('res.partner', 'Tenant', related='property_id.tenant_id', store=True)
    owner_id = fields.Many2one('res.partner', 'Owner', related='property_id.owner_id', store=True)
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.company)
    
    request_date = fields.Date('Request Date', default=fields.Date.context_today)
    issue_type = fields.Char('Issue Type')
    description = fields.Text('Description', required=True)
    priority = fields.Selection([('0', 'Low'), ('1', 'Normal'), ('2', 'High'), ('3', 'Urgent')], string='Priority', default='1')
    responsible_id = fields.Many2one('res.users', 'Responsible User', default=lambda self: self.env.user, tracking=True)
    
    status = fields.Selection([
        ('new', 'New'),
        ('assigned', 'Assigned'),
        ('in_progress', 'In Progress'),
        ('done', 'Done'),
        ('cancelled', 'Cancelled')
    ], string='Status', default='new', tracking=True)
    
    deadline = fields.Date('Deadline')
    cost = fields.Float('Cost')
    notes = fields.Html('Notes')

    document_count = fields.Integer(compute='_compute_document_count')
    project_id = fields.Many2one('project.project', string='Project')
    task_ids = fields.One2many('project.task', 'maintenance_id', string='Tasks')
    task_count = fields.Integer(compute='_compute_task_count')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('bls.property.maintenance') or _('New')
        return super().create(vals_list)

    def _compute_document_count(self):
        for rec in self:
            count = self.env['bls.document'].search_count([('related_record', '=', f'bls.property.maintenance,{rec.id}')])
            rec.document_count = count

    def _compute_task_count(self):
        for rec in self:
            rec.task_count = len(rec.task_ids)

    def action_view_documents(self):
        self.ensure_one()
        return {
            'name': _('Documents'),
            'type': 'ir.actions.act_window',
            'res_model': 'bls.document',
            'view_mode': 'list,form',
            'domain': [('related_record', '=', f'bls.property.maintenance,{self.id}')],
            'context': {'default_related_record': f'bls.property.maintenance,{self.id}'},
        }

    def action_view_tasks(self):
        self.ensure_one()
        return {
            'name': _('Tasks'),
            'type': 'ir.actions.act_window',
            'res_model': 'project.task',
            'view_mode': 'list,form',
            'domain': [('maintenance_id', '=', self.id)],
            'context': {
                'default_maintenance_id': self.id,
                'default_project_id': self.project_id.id,
            },
        }
