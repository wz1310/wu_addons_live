# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)


class Wuchecker(models.Model):
    _name = 'wu.checker'
    _description = 'Master Checker'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string="User ID", required=True,track_visibility='onchange')
    pwd = fields.Char(string="Password", required=True,track_visibility='onchange')


    @api.model
    def get_login(self,user_id,pwd):
        data = False
        login = self.search([('name','=',user_id),('pwd','=',pwd)])
        if login:
            data = True
        else:
            data = False
        return data

class inherits_sp(models.Model):
    _inherit = 'stock.picking'
    
    checker = fields.Many2many('wu.checker',string='Checker')

    def hst_val(self,user):
        msgs = []
        msgs.append("%s has validated this record" %(user,))
        self.message_post(body=msgs[0])

    def cek_moreqty(self):
        for x in self.move_line_ids_without_package:
            if x.qty_done > x.product_uom_qty:
                # print("LEBIH BESAR===============",x.qty_done,x.product_uom_qty)
                x.qty_done = 0
                # raise UserError(_("QTY MOREEEE"))

class inherits_sml(models.Model):
    _inherit = 'stock.move.line'

    def update_qtydone(self,qty_d):
        self.qty_done = self.qty_done + 1


# class inherits_over_qty(models.TransientModel):
#     _inherit = 'stock.overprocessed.transfer'

#     def action_confirm(self):
#         res = super(inherits_over_qty, self).action_confirm()
#         if self.env.user.has_group('stock.group_stock_user') and not self.env.user.has_group('stock.group_stock_manager'):
#             raise UserError(_("You cant do this action"))
#         return res