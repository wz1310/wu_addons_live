# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)

class InheritStatement(models.Model):
    _inherit = 'account.bank.statement'

    @api.model
    def create(self, vals):
        line = super(InheritStatement, self).create(vals)
        line.balance_end_real = line.balance_end
        return line

    def write(self, vals):
        # res = super(InheritStatement, self).write(vals)
        vals['balance_end_real'] = self.balance_end
        return super(InheritStatement, self).write(vals)