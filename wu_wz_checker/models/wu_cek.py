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


class Wuchecked(models.Model):
    _name = 'wu.product.checked'
    _description = 'Product Checked'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    date = fields.Date(string="Date")
    product = fields.Many2one('product.product')
    bcd = fields.Char(related='product.barcode')
    do_number = fields.Many2one('stock.picking')



class inherits_sp(models.Model):
    _inherit = 'stock.picking'
    
    checker = fields.Many2many('wu.checker',string='Checker')
    was_cek = fields.Boolean()

    def check_free(self):
        duplicates = []
        lis = [x.product_id.id for x in self.move_line_ids]
        uniqueList = []
        duplicateList = []
        for i in lis:
            if i not in uniqueList:
                uniqueList.append(i)
            elif i not in duplicateList:
                duplicateList.append(i)
        if len(duplicateList) > 0:
            total = sum([x.qty_cek for x in self.move_line_ids.filtered(lambda x:x.product_id.id in duplicateList)])
            for x in self.move_line_ids.filtered(lambda x:x.product_id.id in duplicateList and x.qty_cek == 0):
                if total > 0:
                    x.qty_cek = 1

    def button_nvalidate(self):
        if self.was_cek == True:
            raise UserError(_("This record was checked"))
        for x in self.move_line_ids:
            if x.qty_cek != x.move_id.product_uom_qty:
                view = self.env.ref('stock.view_overprocessed_transfer')
                # wiz = self.env['stock.overprocessed.transfer'].create({'picking_id': x.id})
                return {
                    'type': 'ir.actions.act_window',
                    'view_mode': 'form',
                    'res_model': 'stock.overprocessed.transfer',
                    'views': [(view.id, 'form')],
                    'view_id': view.id,
                    'target': 'new',
                    # 'res_id': wiz.id,
                    'context': self.env.context,
                }


    def change_was_cek(self):
        print("CEKKKKKK")
        for x in self.move_line_ids:
            for y in range(int(x.qty_cek)):
                self.env.cr.execute("""INSERT INTO 
                    wu_product_checked("date","create_uid","create_date","product","do_number")
                    VALUES(%s,%s,%s,%s,%s)""",(
                        x.date,
                        self.env.user.id,
                        fields.Datetime.now(),
                        x.product_id.id,
                        self.id
                        ))
                # self.env['wu.product.checked'].create({
                #     'date':fields.Datetime.now().date(),
                #     'product':x.product_id.id,
                #     'do_number':self.id,
                #     })
        self.was_cek = True


    def hst_val(self,user):
        print("HST")
        msgs = []
        msgs.append("%s has validated this record" %(user,))
        self.message_post(body=msgs[0])

    def cek_moreqty(self):
        print("CEK MOREEEEEEEEE QTY")
        for x in self.move_line_ids_without_package:
            if x.qty_cek > x.move_id.product_uom_qty:
                print("============>",x.product_uom_qty)
                # print("LEBIH BESAR===============",x.qty_done,x.product_uom_qty)
                x.qty_cek = 0
                # raise UserError(_("QTY MOREEEE"))

class inherits_sml(models.Model):
    _inherit = 'stock.move.line'

    qty_cek = fields.Float()
    customer =  fields.Char(related='picking_id.partner_id.name')

    def update_qtydone(self,qty_d):
        self.qty_cek = self.qty_cek + 1


# class inherits_over_qty(models.TransientModel):
#     _inherit = 'stock.overprocessed.transfer'

#     def action_confirm(self):
#         res = super(inherits_over_qty, self).action_confirm()
#         if self.env.user.has_group('stock.group_stock_user') and not self.env.user.has_group('stock.group_stock_manager'):
#             raise UserError(_("You cant do this action"))
#         return res