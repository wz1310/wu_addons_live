# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)


class WuSalesTarget(models.Model):
	_name = 'wu.sales.target'
	_description = 'Master Sales Target'
	_inherit = ['mail.thread', 'mail.activity.mixin']

	name = fields.Many2one('res.users',string="Sales Person")
	target = fields.Float(string="Target")
	date_from = fields.Date(string="Start")
	date_to = fields.Date(string="To")
	company_id = fields.Many2one('res.company',string="Company")
	analytic = fields.Boolean(string='Use analytic')
	analytic_ac_id = fields.Many2many('account.analytic.account',string='Analytic account')

	def calc_target(self):
		if len(tuple(self.env.context['allowed_company_ids']))>1:
			m_comp = "AND so.company_id in %s" % str(tuple(self.env.context['allowed_company_ids']))
		else:
			m_comp = "AND so.company_id = %s" % str(self.env.company.id)
		if self.env.user.has_group('wu_wz_target_pencapaian.group_target_staff'):
			leader = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search([('active','=',True),('members','in',self.env.user.id)])
			acc_idss = "AND sol.analytic_account_so in %s" % str(tuple([y.id for y in leader.analytic_ac_id])) if leader.analytic_ac_id else "--AND so.user_id"
			sales_person = "AND so.user_id = %s"%str(self.env.user.id)
			select_date = """
			SELECT date_trunc('month', current_date)::DATE AS start_date,(date_trunc('month', current_date) +
			interval '1 month - 1 day')::DATE AS end_date
			"""
			cr= self.env.cr
			cr.execute(select_date,())
			resultv= cr.dictfetchall()
			query="""
			SELECT ru.login AS cs_name,
			sum(sol.price_total) AS total_am,
			so.user_id AS user_id
			FROM sale_order so
			LEFT JOIN res_users ru ON ru.id = so.user_id
			LEFT JOIN sale_order_line sol ON sol.order_id = so.id
			-- WHERE so.company_id = 1
			WHERE so.state = 'done'
			"""+sales_person+"""
			"""+acc_idss+"""
			--"""+m_comp+"""
			AND so.invoice_status = 'invoiced'
			AND so.date_order + interval '7 hour' BETWEEN %s AND %s
			GROUP BY ru.login,so.user_id
			ORDER BY cs_name
			"""
			cr= self.env.cr
			cr.execute(query,(resultv[0]['start_date'],resultv[0]['end_date']))
			results= cr.dictfetchall()
			if results:
				totals = sum([x['total_am'] for x in results])
				if len([x['user_id'] for x in results])>1:
					users_id = "AND name in %s" % str(tuple([x['user_id'] for x in results]))
				else:
					users_id = "AND name = %s" % str([x['user_id'] for x in results][0])
				data_target="""
				SELECT
				COALESCE(sum(target),0)
				FROM wu_sales_target
				WHERE %s >= date_from
				AND %s <= date_to
				"""+users_id+"""
				"""
				ct= self.env.cr
				ct.execute(data_target,(resultv[0]['start_date'],resultv[0]['end_date']))
				resultq= ct.fetchone()
				perc = 0
				if resultq[0]>0:
					perc = (totals/resultq[0])*100
				return [resultq[0],totals,perc]
			else:
				return [0,0,0]
		if self.env.user.has_group('wu_wz_target_pencapaian.group_target_direktur'):
			leader = self.env['crm.team'].search([('active','=',True),('user_id','!=',False)])
			sales_person = "AND so.user_id in %s" % str(tuple([y.id for y in leader.members])) if len([y.id for y in leader.members])>1 else "AND so.user_id = %s" % str([y.id for y in leader.members][0])
			select_date = """
			SELECT date_trunc('month', current_date)::DATE AS start_date,(date_trunc('month', current_date) +
			interval '1 month - 1 day')::DATE AS end_date
			"""
			cr= self.env.cr
			cr.execute(select_date,())
			resultv= cr.dictfetchall()
			query="""
			SELECT ru.login AS cs_name,
			sum(sol.price_total) AS total_am,
			so.user_id AS user_id
			FROM sale_order so
			LEFT JOIN res_users ru ON ru.id = so.user_id
			LEFT JOIN sale_order_line sol ON sol.order_id = so.id
			-- WHERE so.company_id = 1
			WHERE so.state = 'done'
			"""+sales_person+"""
			--"""+m_comp+"""
			AND so.invoice_status = 'invoiced'
			AND so.date_order BETWEEN date(%s) - interval '7 hour' AND %s
			GROUP BY ru.login,so.user_id
			ORDER BY cs_name
			"""
			cr= self.env.cr
			cr.execute(query,(resultv[0]['start_date'],resultv[0]['end_date']))
			results= cr.dictfetchall()
			if results:
				totals = sum([x['total_am'] for x in results])
				if len([y.id for y in leader.members])>1:
					users_id = "AND name in %s" % str(tuple([y.id for y in leader.members]))
				else:
					users_id = "AND name = %s" % str([y.id for y in leader.members][0])
				data_target="""
				SELECT
				COALESCE(sum(target),0)
				FROM wu_sales_target
				WHERE %s >= date_from
				AND %s <= date_to
				"""+users_id+"""
				"""
				ct= self.env.cr
				ct.execute(data_target,(resultv[0]['start_date'],resultv[0]['end_date']))
				resultq= ct.fetchone()
				perc = 0
				if resultq[0]>0:
					perc = (totals/resultq[0])*100
				return [resultq[0],totals,perc]
			else:
				return [0,0,0]
		if self.env.user.has_group('wu_wz_target_pencapaian.group_target_manager'):
			leader = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search([('active','=',True),('user_id','=',self.env.user.id)])
			acc_idss = "AND sol.analytic_account_so in %s" % str(tuple([y.id for y in leader.analytic_ac_id])) if leader.analytic_ac_id else "--AND so.user_id"
			sales_person = "AND so.user_id in %s" % str(tuple([y.id for y in leader.members])) if len([y.id for y in leader.members])>1 else "AND so.user_id = %s" % str([y.id for y in leader.members][0])
			select_date = """
			SELECT date_trunc('month', current_date)::DATE AS start_date,(date_trunc('month', current_date) +
			interval '1 month - 1 day')::DATE AS end_date
			"""
			cr= self.env.cr
			cr.execute(select_date,())
			resultv= cr.dictfetchall()
			query="""
			SELECT ru.login AS cs_name,
			sum(sol.price_total) AS total_am,
			so.user_id AS user_id
			FROM sale_order so
			LEFT JOIN res_users ru ON ru.id = so.user_id
			LEFT JOIN sale_order_line sol ON sol.order_id = so.id
			-- WHERE so.company_id = 1
			WHERE so.state = 'done'
			"""+sales_person+"""
			"""+acc_idss+"""
			--"""+m_comp+"""
			AND so.invoice_status = 'invoiced'
			AND so.date_order::DATE BETWEEN %s AND %s
			GROUP BY ru.login,so.user_id
			ORDER BY cs_name
			"""
			cr= self.env.cr
			cr.execute(query,(resultv[0]['start_date'],resultv[0]['end_date']))
			results= cr.dictfetchall()
			if results:
				totals = sum([x['total_am'] for x in results])
				if len([y.id for y in leader.members])>1:
					users_id = "AND name in %s" % str(tuple([y.id for y in leader.members]))
				else:
					users_id = "AND name = %s" % str([y.id for y in leader.members][0])
				data_target="""
				SELECT
				COALESCE(sum(target),0)
				FROM wu_sales_target
				WHERE %s >= date_from
				AND %s <= date_to
				"""+users_id+"""
				"""
				ct= self.env.cr
				ct.execute(data_target,(resultv[0]['start_date'],resultv[0]['end_date']))
				resultq= ct.fetchone()
				if leader.analytic_ac_id:
					target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','in',tuple([y.id for y in leader.analytic_ac_id]))]).filtered(lambda c:c.analytic == True  and c.name.id in tuple([y.id for y in leader.members]) and str(c.date_from) >= str(resultv[0]['start_date']) and  str(c.date_to) <= str(resultv[0]['end_date']))
				else:
					target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda c:c.analytic == False and c.name.id in tuple([y.id for y in leader.members]) and str(c.date_from) >= str(resultv[0]['start_date']) and  str(c.date_to) <= str(resultv[0]['end_date']))
				# target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda c:c.analytic == False and c.name.id in [x['user_id'] for x in results] and str(c.date_from) >= str(resultv[0]['start_date']) and  str(c.date_to) <= str(resultv[0]['end_date']) if not leader.analytic_ac_id else c.analytic == True and c.analytic_ac_id in tuple([y.id for y in leader.analytic_ac_id]) and c.name.id in [x['user_id'] for x in results] and str(c.date_from) >= str(resultv[0]['start_date']) and  str(c.date_to) <= str(resultv[0]['end_date']))
				perc = 0
				if sum([x.target for x in target])>0:
					perc = (totals/sum([x.target for x in target]))*100
				return [sum([x.target for x in target]),totals,perc]
			else:
				return [0,0,0]
		else:
			return ['-']
