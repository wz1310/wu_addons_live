from datetime import datetime
import logging
import base64
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

class POLineInher(models.Model):
    _inherit = 'purchase.order'

    @api.onchange('order_line')
    def get_analytic_account(self):
        for rec in self.order_line:
            acc = rec.product_id.product_tmpl_id.analytic_account_id.filtered(lambda x:x.company_id.id == self.company_id.id)
            if acc:
                rec.account_analytic_id = acc
            else:
                rec.account_analytic_id = rec.account_analytic_id

# class POLineInher(models.Model):
#     _inherit = 'purchase.order'

#     @api.onchange('order_line')
#     def get_analytic_account(self):
#         for rec in self.order_line:
#             acc = rec.product_id.product_tmpl_id.analytic_account_id.filtered(lambda x:x.company_id.id == self.company_id.id)
#             if acc:
#                 rec.account_analytic_id = acc
#             else:
#                 rec.account_analytic_id = rec.account_analytic_id

# class POLineInher(models.Model):
#     _inherit = 'purchase.order'

#     @api.onchange('order_line')
#     def get_analytic_account(self):
#         for rec in self.order_line:
#             acc = rec.product_id.product_tmpl_id.analytic_account_id.filtered(lambda x:x.company_id.id == self.company_id.id)
#             if acc:
#                 rec.account_analytic_id = acc
#             else:
#                 rec.account_analytic_id = rec.account_analytic_id