# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)

class inherit_payment(models.Model):
    _inherit = 'account.payment'

    amount_due = fields.Float(compute='find_amount')

    def find_amount(self):
        for x in self:
            x.amount_due = False
            find = x.env['account.move'].sudo().search([('id', 'in', [y.id for y in x.reconciled_invoice_ids])])
            amount = sum([x.amount_residual for x in find])
            x.amount_due = amount