# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)


class inherit_sp(models.Model):
    _inherit = 'res.users'

    warehouse_ids = fields.Many2many('stock.warehouse',string='Warehouse')