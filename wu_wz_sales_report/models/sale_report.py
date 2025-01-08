# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)


class SaleReportInherit(models.Model):
    _inherit = 'sale.report'

    customer_city = fields.Char('Customer City')
    customer_state = fields.Char('Customer State')

    def _query(self, with_clause='', fields={}, groupby='', from_clause=''):
        fields['customer_city'] = ', s.customer_city as customer_city'
        fields['customer_state'] = ', s.customer_state as customer_state'

        groupby += ', s.customer_city'
        groupby += ', s.customer_state'

        return super(SaleReportInherit, self)._query(with_clause, fields, groupby, from_clause)