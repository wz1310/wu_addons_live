# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)


class inherit_val_sp(models.Model):
    _inherit = 'stock.picking'

    can_validate = fields.Boolean(compute='can_validates')

    def can_validates(self):
        for x in self:
            x.can_validate = True
            if x.picking_type_id.code == 'internal':
                destination = x.env['ir.config_parameter'].sudo().search([('key','=','prevent_destination')]).value
                userv = x.env['ir.config_parameter'].sudo().search([('key','=','user_int_validate')]).value
                if x.location_dest_id.id in json.loads(destination):
                    if x.env.user.id not in json.loads(userv):
                        x.can_validate = False