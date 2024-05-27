# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)


class inherit_sp(models.Model):
    _inherit = 'res.users'

    warehouse_ids = fields.Many2many('stock.warehouse',string='Warehouse')


class inherit_so_usr(models.Model):
    _inherit = 'sale.order'

    @api.onchange('company_id')
    def _onchange_company_id(self):
    	if self.company_id:
    		if len(self.env.user.warehouse_ids)>0:
    			return {'domain': {'warehouse_id': [('id', 'in', self.env.user.warehouse_ids.ids)]}}
    		warehouse_id = self.env['ir.default'].get_model_defaults('sale.order').get('warehouse_id')
    		self.warehouse_id = warehouse_id or self.env['stock.warehouse'].search([('company_id', '=', self.company_id.id)], limit=1)