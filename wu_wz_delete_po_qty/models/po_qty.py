from datetime import datetime
import logging
import base64
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

class PoOrdervLine1(models.Model):
    _inherit = 'purchase.order'

    def delete_qty_po(self):
        for x in self.order_line:
            if x.qty_received == 0:
                x.product_qty = 0.0
            else:
                raise UserError("Discount should not be greater than the price.")
