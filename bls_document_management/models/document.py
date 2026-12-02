from odoo import models, fields, api, _
from datetime import date, timedelta

class Document(models.Model):
    _name = 'bls.document'
    _description = 'Document'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Document Name', required=True, tracking=True)
    
    file_data = fields.Binary(string='File', compute='_compute_file_data', inverse='_inverse_file_data', required=True)
    file_name = fields.Char(string='File Name')
    attachment_id = fields.Many2one('ir.attachment', string='Attachment', ondelete='cascade')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company, tracking=True)
    folder_id = fields.Many2one('bls.document.folder', string='Workspace/Folder', tracking=True)
    document_type_id = fields.Many2one('bls.document.type', string='Document Type', tracking=True)
    tag_ids = fields.Many2many('bls.document.tag', string='Tags')
    
    owner_id = fields.Many2one('res.users', string='Owner', default=lambda self: self.env.user, tracking=True)
    responsible_id = fields.Many2one('res.users', string='Responsible User', tracking=True)
    
    status = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('approved', 'Approved'),
        ('archived', 'Archived'),
        ('expired', 'Expired')
    ], string='Status', default='draft', tracking=True)
    
    issue_date = fields.Date(string='Issue Date', tracking=True)
    expiry_date = fields.Date(string='Expiry Date', tracking=True)
    reminder_days = fields.Integer(string='Reminder Days Before Expiry', default=30)
    
    mimetype = fields.Char(related='attachment_id.mimetype', string="Mime Type")
    file_size = fields.Integer(related='attachment_id.file_size', string="File Size")
    
    related_record = fields.Reference(string='Related Record', selection='_selection_target_model')
    res_model_id = fields.Many2one('ir.model', string='Related Model', compute='_compute_res_model_id', store=True)

    @api.depends('related_record')
    def _compute_res_model_id(self):
        for rec in self:
            if rec.related_record:
                model_name = rec.related_record._name
                model = self.env['ir.model'].sudo().search([('model', '=', model_name)], limit=1)
                rec.res_model_id = model.id
            else:
                rec.res_model_id = False
    
    access_type = fields.Selection([
        ('private', 'Private'),
        ('managers', 'Managers & Owner'),
        ('specific', 'Specific Users')
    ], string='Access', default='managers', required=True)
    access_user_ids = fields.Many2many('res.users', 'document_access_users_rel', string='Specific Users')
    
    auto_delete = fields.Boolean(string='Auto Delete', help='Automatically delete when expired or archived.')

    @api.depends('attachment_id', 'attachment_id.datas')
    def _compute_file_data(self):
        for rec in self:
            rec.file_data = rec.attachment_id.datas if rec.attachment_id else False

    def _inverse_file_data(self):
        for rec in self:
            if rec.file_data:
                if rec.attachment_id:
                    rec.attachment_id.write({
                        'datas': rec.file_data,
                        'name': rec.file_name or rec.name or 'document'
                    })
                else:
                    attachment = self.env['ir.attachment'].create({
                        'name': rec.file_name or rec.name or 'document',
                        'datas': rec.file_data,
                        'res_model': self._name,
                        'res_id': rec.id if isinstance(rec.id, int) else 0,
                    })
                    rec.attachment_id = attachment.id
            else:
                if rec.attachment_id:
                    rec.attachment_id.unlink()
                    rec.attachment_id = False

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for record in records:
            if record.attachment_id and not record.attachment_id.res_id:
                record.attachment_id.write({'res_id': record.id})
        return records

    @api.model
    def _selection_target_model(self):
        models = self.env['ir.model'].sudo().search([])
        return [(model.model, model.name) for model in models]
    
    description = fields.Text(string='Description/Notes')
    active = fields.Boolean(default=True)
    
    def action_set_active(self):
        self.status = 'active'
        
    def action_set_approved(self):
        self.status = 'approved'
        
    def action_set_archived(self):
        self.status = 'archived'

    @api.model
    def _cron_check_expiry(self):
        today = fields.Date.today()
        # Find documents expiring soon
        for doc in self.search([('status', 'not in', ['expired', 'archived']), ('expiry_date', '!=', False)]):
            if doc.expiry_date <= today:
                doc.status = 'expired'
                doc._create_expiry_activity('Document has expired.')
            elif doc.reminder_days > 0 and (doc.expiry_date - timedelta(days=doc.reminder_days)) <= today:
                doc._create_expiry_activity(f'Document will expire on {doc.expiry_date}.')

    def _create_expiry_activity(self, note):
        user_id = self.responsible_id.id or self.owner_id.id or self.env.user.id
        self.activity_schedule(
            'mail.mail_activity_data_todo',
            summary='Document Expiry Reminder',
            note=note,
            user_id=user_id,
            date_deadline=self.expiry_date
        )
