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
    
    @api.onchange('warehouse_id')
    def _onchange_wh_id(self):
    	for x in self:
    		if len(self.env.user.warehouse_ids)>0:
    			if x.warehouse_id.id not in self.env.user.warehouse_ids.ids:
    				raise UserError(_("You can not use this warehuse .."))