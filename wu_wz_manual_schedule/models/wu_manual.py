# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)

class inherit_acc_schedule(models.Model):
    _inherit = 'account.move'

    def create_sc_manual(self):
        cari_sc = self.env['ir.cron'].sudo().search([('name','=','SEND TAGIHAN %s'%self.name)])
        if cari_sc:
            cari_sc.sudo().unlink()
        create = self.schedule_wa_api_tagihan(self.partner_id.phone,self.partner_id.name,self.name,self.amount_total,self.invoice_date_due,self.id)
        cari_lagi = self.env['ir.cron'].sudo().search([('name','=','SEND TAGIHAN %s'%self.name)])
        if cari_lagi:
            msgs = []
            msgs.append("Manual schedule has created")
            self.message_post(body=msgs[0])
            return {
                'effect': {
                'type': 'rainbow_man',
                }
            }
        else:
            raise UserError("Schedule not create")