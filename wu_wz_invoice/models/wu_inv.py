# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)

class inherit_vbill(models.Model):
    _inherit = 'account.move'

    do_names = fields.Char(string="Do. Name")

    def delete_act_serv(self):
    	self.env.cr.execute("""DELETE from ir_act_server ias where ias.id not in
    		(SELECT ic.ir_actions_server_id FROM ir_cron ic
    		WHERE ic.cron_name like '%SEND%')
    		and ias.name like '%SEND%'""")