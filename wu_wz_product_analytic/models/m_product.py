from datetime import datetime
import logging
import base64
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

class ProductsTemplates(models.Model):
    _inherit = 'product.template'

    analytic_account_id = fields.Many2many('account.analytic.account','product_template_rel', string="Analytic account")

    def write(self, vals):
        if 'name' in vals:
            my_name = str(vals['name'])
        else:
            my_name = self.name
        # my_name = str(vals['name'])
        my_id = "id = %s" % str(self.id)
        self.env.cr.execute("""
            UPDATE product_template set name = %s
            WHERE """+my_id+"""
            """,(my_name,))
        return super(ProductsTemplates, self).write(vals)

class SaleLineInher(models.Model):
    _inherit = 'sale.order'

    @api.onchange('order_line')
    def get_analytic_account(self):
        for rec in self.order_line:
        	acc = rec.product_id.product_tmpl_id.analytic_account_id.filtered(lambda x:x.company_id.id == self.company_id.id)
        	if acc:
        		rec.analytic_account_so = acc
        	else:
        		rec.analytic_account_so = rec.analytic_account_so