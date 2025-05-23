# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)

class MasterExpPrd(models.Model):
    _name = 'exp.product'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    product = fields.Many2one('product.product',string='Product')
    qty = fields.Float(compute='location_onchange',string='Quantity')
    location = fields.Many2one('stock.location',string='Location')
    expiration_date = fields.Date(string='Expiration Date')
    divisi = fields.Char(string='Divisi')


    # @api.onchange('location')
    def location_onchange(self):
        for x in self:
            available_qty = 0
            product = x.env['product.product'].browse(x.product.id)
            available_qty = product.with_context({'location' : x.location.id}).qty_available
            x.qty = available_qty