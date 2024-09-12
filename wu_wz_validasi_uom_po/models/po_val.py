# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)

class inherit_sp_po(models.Model):
    _inherit = 'stock.picking'

    uom_val = fields.Boolean(string="Validasi Qty PO",default=False)


    def open_po_val(self):
        for x in self:
            x.uom_val = True