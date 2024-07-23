# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json


class WuCrrestric(models.Model):
    _name = 'wu_cr.restric'
    _description = 'Master Create Restric'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Many2one('res.users',string="User")
    model_id = fields.Many2one('ir.model',string="Model")

    @api.model
    def check_restric(self,model_id):
        model_name_id = self.env['ir.model'].search([('model','=',model_id)]).id
        query = """SELECT * FROM "wu_cr_restric" WHERE name=%s AND model_id=%s"""
        cr= self.env.cr
        cr.execute(query,(self.env.user.id,model_name_id))
        result= cr.fetchall()
        return result

    def akses(self):
        raise UserError("Your access has been restricted")