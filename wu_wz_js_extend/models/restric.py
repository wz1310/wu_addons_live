# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json


class Wurestric(models.Model):
    _name = 'wu.restric'
    _description = 'Master Restric'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Many2one('res.users',string="User")
    menu_id = fields.Many2one('ir.ui.menu',string="Menu")

    @api.model
    def check_restric(self,menu_id):
    	query = """SELECT * FROM "wu_restric" WHERE name=%s AND menu_id=%s"""
    	cr= self.env.cr
    	cr.execute(query,(self.env.user.id,menu_id))
    	result= cr.fetchall()
    	return result

    def akses(self):
    	raise UserError("Your access has been restricted")