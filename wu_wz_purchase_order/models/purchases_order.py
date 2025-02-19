# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)

class inherit_po(models.Model):
    _inherit = 'purchase.order'

    tot_disc = fields.Float(compute='tot_discount',string="Discount")

    def tot_discount(self):
    	for y in self:
    		y.tot_disc = 0
    		y.tot_disc = sum([((x.product_qty*x.price_unit)*x.discount)/100 if x.discount > 0 else x.nrs_discount_rp
            for x in y.order_line])
