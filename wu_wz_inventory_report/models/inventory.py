# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api,fields, models, _
from odoo.osv import expression


class StockQuantityHistoryCustom(models.TransientModel):
    _inherit = 'stock.quantity.history'

    location = fields.Many2one('stock.location')

    def open_at_date(self):
        location = None
        tree_view_id = self.env.ref('stock.view_stock_product_tree').id
        form_view_id = self.env.ref('stock.product_form_view_procurement_button').id
        domain = [('type', '=', 'product')]
        product_id = self.env.context.get('product_id', False)
        product_tmpl_id = self.env.context.get('product_tmpl_id', False)
        if product_id:
            domain = expression.AND([domain, [('id', '=', product_id)]])
        elif product_tmpl_id:
            domain = expression.AND([domain, [('product_tmpl_id', '=', product_tmpl_id)]])
        if self.location:
            prd =self.env['stock.quant'].search([('location_id','=',self.location.id)]).product_id.ids
            domain += [('id','in',prd)]
            location=self.location.id
            # domain += [('stock_quant_ids.location_id','=',self.location.id)]
        # We pass `to_date` in the context so that `qty_available` will be computed across
        # moves until date.
        action = {
            'type': 'ir.actions.act_window',
            'views': [(tree_view_id, 'tree'), (form_view_id, 'form')],
            'view_mode': 'tree,form',
            'name': _('Products'),
            'res_model': 'product.product',
            'domain': domain,
            'context': dict(self.env.context, to_date=self.inventory_datetime, location=self.location.id),
        }
        return action
