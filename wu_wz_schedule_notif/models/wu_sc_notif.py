# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)


class Wuscnotif(models.Model):
    _name = 'wu.sc.notif'
    _description = 'Master Schedule Notif'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Many2one('res.users',string="User ID")
    notif = fields.Boolean(string="Notif")


    def cek_active(self):
        value = self.sudo().search([('name','=',self.env.user.id),('notif','=',True)])
        if value.id:
            return 1
        else:
            return 0


    def inactive(self):
        value = self.sudo().search([('name','=',self.env.user.id)])
        if value.id:
            value.notif = False

    def active_schedule(self):
        self.env.cr.execute("""UPDATE wu_sc_notif
            SET notif = 't'
            """)