# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)

class inherit_retur(models.TransientModel):
    _inherit = 'stock.return.picking'

    retur = fields.Boolean(string="Retur")
    batal = fields.Boolean(string="Pembatalan Nota")

    def create_returns(self):
        res = super(inherit_retur, self).create_returns()
        if self.retur == True and self.batal == True:
            raise UserError(_("Silahkan centang salah satu retur atau pembatalan nota . . ."))
        return res

    def _create_returns(self):
        picking_id , picking_type = super(inherit_retur, self)._create_returns()
        picking_obj = self.env['stock.picking'].browse(picking_id)
        picking_obj.retur = self.retur
        picking_obj.batal = self.batal
        return picking_id , picking_type

class inherit_sp(models.Model):
    _inherit = 'stock.picking'

    retur = fields.Boolean(string="Retur")
    batal = fields.Boolean(string="Pembatalan Nota")
    titip = fields.Boolean(string="DO Titipan")
    spk = fields.Boolean(string="SPK Teknisi")