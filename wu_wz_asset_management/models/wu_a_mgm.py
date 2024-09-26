# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)


class AssetMgm(models.Model):
    _name = 'wu.asset.management'
    _description = 'Asset Management'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string="Name", required=True,track_visibility='onchange', default="New")
    categories = fields.Many2one('wu.ctg.asset.management',string="Categories",track_visibility='onchange')


class CtgAssetMgm(models.Model):
    _name = 'wu.ctg.asset.management'
    _description = 'Categories Asset Management'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'complete_name'
    _order = 'complete_name'

    name = fields.Char(string="Name", required=True,track_visibility='onchange', default="New")
    prt_ctg = fields.Many2one('wu.ctg.asset.management',track_visibility='onchange')
    complete_name = fields.Char(
        'Complete Name', compute='_compute_complete_name',
        store=True)

    @api.depends('name', 'prt_ctg.complete_name')
    def _compute_complete_name(self):
        for category in self:
            if category.prt_ctg:
                category.complete_name = '%s / %s' % (category.prt_ctg.complete_name, category.name)
            else:
                category.complete_name = category.name