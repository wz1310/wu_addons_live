# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)


class Appdisc_so(models.Model):
    _inherit = 'sale.order'

    cek_disc = fields.Boolean(compute='check_disc', default=False)
    trust_disc = fields.Boolean(default=False)

    def action_confirm(self):
        res = super(Appdisc_so, self).action_confirm()
        for x in self:
            if x.cek_disc and not x.trust_disc:
                raise UserError(_('This process requires approval for the discount.'))
        return res

    def check_disc(self):
        self.cek_disc = self.cek_disc
        if any(line.ns_disc_total for line in self.order_line):
            for x in self:
                x.cek_disc = True

    def allow_disc(self):
        for x in self:
            x.trust_disc = True
            x.val_user(self.env.user.name)

    def cnc_disc(self):
        for x in self:
            x.trust_disc = False

    def copy_data(self, default=None):
        if default is None:
            default = {}
        if 'trust_disc' not in default:
            default['trust_disc'] = False
        return super(Appdisc_so, self).copy_data(default)

    def val_user(self,user):
        msgs = []
        msgs.append("%s has validated this record" %(user,))
        self.message_post(body=msgs[0])