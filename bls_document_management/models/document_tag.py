# -*- coding: utf-8 -*-
from odoo import models, fields

class DocumentTag(models.Model):
    _name = 'bls.document.tag'
    _description = 'Document Tag'

    name = fields.Char('Tag Name', required=True)
    color = fields.Integer('Color Index')
    active = fields.Boolean(default=True)
