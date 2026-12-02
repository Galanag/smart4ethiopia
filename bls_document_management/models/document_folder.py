# -*- coding: utf-8 -*-
from odoo import models, fields

class DocumentFolder(models.Model):
    _name = 'bls.document.folder'
    _description = 'Document Folder / Workspace'
    _order = 'sequence, id'

    name = fields.Char('Folder Name', required=True)
    parent_id = fields.Many2one('bls.document.folder', string='Parent Folder', index=True, ondelete='cascade')
    child_ids = fields.One2many('bls.document.folder', 'parent_id', string='Subfolders')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    def name_get(self):
        res = []
        for folder in self:
            name = folder.name
            current = folder.parent_id
            while current:
                name = f"{current.name} / {name}"
                current = current.parent_id
            res.append((folder.id, name))
        return res
