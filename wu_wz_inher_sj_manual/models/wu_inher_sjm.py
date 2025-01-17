# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)


class InherSJManual(models.Model):
    _inherit = 'sj.manual'

    user_id_sjm = fields.Many2one('res.users',string="Salesperson")

    def button_done(self):
        # res = super(InherSJManual, self).button_done()
        new_so = self.env['sale.order'].sudo().create({
            'partner_id':self.partner_id.id,
            'customer_state':self.partner_id.state_id.name,
            'customer_city':self.partner_id.city,
            'no_sj_manual':self.id,
            'user_id':self.user_id_sjm.id,
            'warehouse_id':self.warehouse_id.id
            })
        if new_so:
            for x in self.sj_line_ids:
                new_so.sudo().write({
                    'order_line':[(0, 0,{
                        'product_id': x.product_id.id
                        })]
                    })
        self.state = 'done'
        # return res