# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)


class inherit_rus(models.Model):
    _inherit = 'res.users'

    division = fields.Char()


class inherit_rps(models.Model):
    _inherit = 'res.partner'

    sales = fields.Many2one('res.users')
    division = fields.Char()


    def update_ru_rp(self):
        self.env.cr.execute("""
            UPDATE res_partner SET sales =
            (
            WITH data AS
            (
            SELECT DISTINCT ON (so.partner_id) so.user_id FROM sale_order so
            LEFT JOIN res_users ru ON ru.id = so.user_id
            WHERE so.state = 'done'
            AND so.invoice_status = 'invoiced'
            AND so.partner_id = res_partner.id
            ORDER BY so.partner_id,so.date_order ASC
            )
            SELECT user_id FROM data
            )
            WHERE active = 't'
            """)
        self.env.cr.execute("""
            UPDATE res_partner SET division =
            (
            SELECT ru.division FROM res_users ru
            WHERE ru.id = res_partner.sales
            )
            WHERE active = 't'
            """)