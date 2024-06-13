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
    	self.env.cr.execute("""DELETE from ir_act_server ias where ias.id in
            (SELECT id from ir_act_server WHERE id not in
            (SELECT ic.ir_actions_server_id FROM ir_cron ic
            WHERE ic.cron_name like '%SEND%')
            AND name like '%SEND%'
            limit 10000)
            and ias.name like '%SEND%'
            """)

    def mn_schedule(self):
    	nma_inv = self.env['ir.config_parameter'].sudo().search([('key','=','nma_inv')]).value
    	query = """
    	SELECT * FROM "account_move"
    	WHERE name in """+nma_inv+""" """
    	cr= self.env.cr
    	cr.execute(query,())
    	results= cr.dictfetchall()
    	for x in results:
    		self.env['account.move'].search([('id','=',x['id'])]).create_sc_manual()