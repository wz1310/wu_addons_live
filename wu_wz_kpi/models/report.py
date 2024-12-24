# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, api, fields, _
from odoo.tools.misc import format_date


class report_my_target_pencapaian(models.AbstractModel):
	_name = "kpi.custom"
	_description = "KPI"
	_inherit = 'account.report'

	filter_date = {'mode': 'range', 'filter': 'this_month'}
	filter_unfold_all = None
	# filter_partner = True
	order_selected_column = {'default': 0}


	def transform_to_rupiah_format(self,value):
		str_value = str(value)
		separate_decimal = str_value.split(".")
		after_decimal = separate_decimal[0]
		before_decimal = separate_decimal[1]

		reverse = after_decimal[::-1]
		temp_reverse_value = ""

		for index, val in enumerate(reverse):
			if (index + 1) % 3 == 0 and index + 1 != len(reverse):
				temp_reverse_value = temp_reverse_value + val + "."
			else:
				temp_reverse_value = temp_reverse_value + val

		temp_result = temp_reverse_value[::-1]

		return "Rp " + temp_result + "," + before_decimal

	def _get_omset(self,starts,ends):
		selects = """
		SELECT
		COALESCE(sum(sol.price_total),0) AS total_am
		FROM sale_order so
		LEFT JOIN res_users ru ON ru.id = so.user_id
		LEFT JOIN sale_order_line sol ON sol.order_id = so.id
		-- WHERE so.company_id = 1
		WHERE so.state = 'done'
		AND so.invoice_status = 'invoiced'
		AND so.date_order::DATE BETWEEN %s
		AND %s
		"""
		cd= self.env.cr
		cd.execute(selects,(starts,ends))
		rez= cd.fetchone()
		return self.transform_to_rupiah_format(rez[0])

	def _get_columns_name(self, options):
		columns = [
			{},
			{'name': _("SO terakhir"),'class': 'date','style': 'white-space:nowrap;'},
			{'name': _("Tanggal SO terakhir"),'class': 'date','style': 'white-space:nowrap;'},
			{'name': _("SO sebelumnya"),'class': 'date','style': 'white-space:nowrap;'},
			{'name': _("Tanggal SO sebelumnya"),'class': 'date','style': 'white-space:nowrap;'},
			{'name': _("Kota"),'class': 'date','style': 'white-space:nowrap;'},
			{'name': _("Provinsi"),'class': 'date','style': 'white-space:nowrap;'},
			{'name': _("Target"),'class': 'number','style': 'white-space:nowrap;'},
			{'name': _("Pencapaian"),'class': 'number','style': 'white-space:nowrap;'},
			{'name': _("%"),'class': 'number','style': 'white-space:nowrap;'}
			# {},{},{},{},{},{},{},{},{},{},{}
		]
		return columns

	def _get_templates(self):
		templates = super(report_my_target_pencapaian, self)._get_templates()
		templates['main_template'] = 'wu_wz_kpi.template_kpi_custom'
		try:
			self.env['ir.ui.view'].get_view_id('wu_wz_kpi.template_kpi_custom_line_report')
			templates['line_template'] = 'wu_wz_kpi.template_kpi_custom_line_report'
		except ValueError:
			pass
		return templates

	@api.model
	def _get_lines(self, options, line_id=None):
		if self.env.user.has_group('wu_wz_target_pencapaian.group_target_staff'):
			lines = []
			domain = [('active','=',True),('members','in',self.env.user.id)]
			leaders = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search(domain)
			if not [y.id for y in leaders.analytic_ac_id]:
				if line_id and 'leader_' in line_id or line_id and 'sales_' in line_id or line_id and 'month_' in line_id or line_id and 'week' in line_id or line_id and 'day' in line_id or line_id and 'so_' in line_id:
					partner_id_str = line_id.split('_')[1]
					domain += [('user_id','=',int(line_id.split('_')[1]))]
				if len(tuple(self.env.context['allowed_company_ids']))>1:
					m_comp = "AND so.company_id in %s" % str(tuple(self.env.context['allowed_company_ids']))
				else:
					m_comp = "AND so.company_id = %s" % str(self.env.company.id)

				leader = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search(domain)
				member = [x.name for x in leader.members]
				awal_tahun = """SELECT date_trunc('year', date(%s))::DATE"""
				cr= self.env.cr
				cr.execute(awal_tahun,(self._context['date_from'],))
				result_awal= cr.dictfetchone()
				for x in leader:
					acc_idss = "AND sol.analytic_account_so in %s" % str(tuple([y.id for y in x.analytic_ac_id])) if x.analytic_ac_id else "--AND so.user_id"
					target = 0
					user_id = x.user_id.id
					m_sale_person = "AND so.user_id = %s" % str(self.env.user.id)
					querya = """SELECT
					ru.login AS cs_name,
					COALESCE(sum(sol.price_total),0) AS total_am,
					so.user_id AS user_id
					FROM sale_order so
					LEFT JOIN res_users ru ON ru.id = so.user_id
					LEFT JOIN sale_order_line sol ON sol.order_id = so.id
					WHERE so.state = 'done'
					AND so.invoice_status = 'invoiced'
					AND so.date_order::DATE BETWEEN %s AND %s
					"""+m_sale_person+"""
					"""+acc_idss+"""
					--"""+m_comp+"""
					GROUP BY ru.login,so.user_id
					ORDER BY cs_name"""
					cr= self.env.cr
					cr.execute(querya,(result_awal['date_trunc'],self._context['date_to']))
					resulta= cr.dictfetchall()
					target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda c:c.analytic == False and c.name.id == self.env.user.id and str(c.date_from) >= str(result_awal['date_trunc']) and  str(c.date_to) <= self._context['date_to'] if not x.analytic_ac_id else c.analytic == True and tuple(c.analytic_ac_id.ids) == tuple([y.id for y in x.analytic_ac_id]) and c.name.id in [y.id for y in x.members] and str(c.date_from) >= str(result_awal['date_trunc']) and  str(c.date_to) <= self._context['date_to'])
					if target:
						percent = (sum(x['total_am'] for x in resulta) / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
					else:
						percent = 0
					vals = {
						'id': 'leader_%s' % (user_id,),
						'name': x.name,
						'level': 2,
						'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
						{'name':self.format_value(sum([x.target for x in target]))},
						{'name':self.format_value(sum(x['total_am'] for x in resulta))},
						{'name':f"{percent:.1%}"}],
						'unfoldable': True,
						'partner_id': user_id,
					}
					lines.append(vals)
					sales_person = "AND so.user_id = %s" % str(self.env.user.id)
					if 'leader_%s' % (user_id,) in options.get('unfolded_lines'):
						query = """SELECT
						ru.login AS cs_name,
						sum(sol.price_total) AS total_am,
						so.user_id AS user_id,
						rp.name AS s_name
						FROM sale_order so
						LEFT JOIN res_users ru ON ru.id = so.user_id
						LEFT JOIN sale_order_line sol ON sol.order_id = so.id
						LEFT JOIN res_partner rp ON rp.id = ru.partner_id
						WHERE so.state = 'done'
						AND so.invoice_status = 'invoiced'
						AND so.date_order::DATE BETWEEN %s AND %s
						"""+sales_person+"""
						"""+acc_idss+"""
						--"""+m_comp+"""
						GROUP BY ru.login,rp.name,so.user_id
						ORDER BY cs_name"""
						cr= self.env.cr
						cr.execute(query,(result_awal['date_trunc'],self._context['date_to']))
						results= cr.dictfetchall()
				
						for values in results:
							target = 0
							target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda d:d.analytic == False and d.name.id == values['user_id'] and str(d.date_from) >= str(result_awal['date_trunc']) and  str(d.date_to) <= self._context['date_to'] if not x.analytic_ac_id else d.analytic == True and tuple(d.analytic_ac_id.ids) == tuple([y.id for y in x.analytic_ac_id]) and d.name.id == values['user_id'] and str(d.date_from) >= str(result_awal['date_trunc']) and  str(d.date_to) <= self._context['date_to'])
							if target:
								percent = (values['total_am'] / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
							else:
								percent = 0
							vals = {
								'id': 'sales_%s_%s' % (values['user_id'],user_id),
								'name': str(result_awal['date_trunc'].strftime('%Y')),
								'level': 2,
								'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
								{'name':self.format_value(sum([x.target for x in target]))},{'name':self.format_value(values['total_am'])},{'name':f"{percent:.1%}"}],
								'unfoldable': True,
								'trust': 'normal',
								'parent_id': 'leader_%s' % (user_id,)
							}
							lines.append(vals)
							if 'sales_%s_%s' % (values['user_id'],user_id):
								m_partner = "AND so.user_id =%s" % str(values['user_id'])
								ms_partner = "AND name =%s" % str(values['user_id'])
								if values['user_id'] == None:
									m_partner = "AND so.user_id IS NULL"
									ms_partner = "AND name IS NULL"
								qry = """
								WITH qry AS(
								SELECT
								ru.id as us_id,
								INITCAP(ru.login) AS login,
								date_trunc('month', so.date_order + interval '7 hour')  AS monthly ,
								sum(sol.price_total) AS tot_month
								FROM sale_order so
								LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
								LEFT JOIN res_company rc ON rc.id = so.company_id
								LEFT JOIN res_users ru ON ru.id = so.user_id
								LEFT JOIN sale_order_line sol ON sol.order_id = so.id
								WHERE so.state = 'done'
								AND so.invoice_status = 'invoiced'
								AND so.date_order::DATE BETWEEN %s AND %s
								"""+m_partner+"""
								"""+acc_idss+"""
								--"""+m_comp+"""
								GROUP BY ru.id,ru.login,monthly
								ORDER BY ru.login,monthly
								) SELECT * FROM qry
								"""
								cd= self.env.cr
								cd.execute(qry,(result_awal['date_trunc'],self._context['date_to']))
								resultx= cd.dictfetchall()
								for linex in resultx:
									select_date = """
									SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')::DATE
									"""
									cr= self.env.cr
									cr.execute(select_date,(linex['monthly'],))
									resulto= cr.fetchone()
									months = ''
									months=str(resulto[0].strftime('%Y-%m-%d'))
									targetz = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda d:d.analytic == False and d.name.id == values['user_id'] and str(d.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(d.date_to) <= months if not x.analytic_ac_id else d.analytic == True and tuple(d.analytic_ac_id.ids) == tuple([y.id for y in x.analytic_ac_id]) and d.name.id == values['user_id'] and str(d.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(d.date_to) <= months)
									if targetz:
										percents = (linex['tot_month'] / sum([x.target for x in targetz])) if sum([x.target for x in targetz])>0 else 0
									else:
										percents = 0
									vals = {
										'id': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id),
										'name': str(linex['monthly'].strftime('%B')),
										'level': 3,
										'trust': 'normal',
										'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
										{'name':self.format_value(sum([x.target for x in targetz]))},{'name':self.format_value(linex['tot_month'])},{'name':f"{percents:.1%}"}],
										# 'unfoldable': True,
										'parent_id': 'sales_%s_%s' % (values['user_id'],user_id)
									}
									lines.append(vals)
				# if lines:
				# 	for x in range(1):
				# 		vals = {
				# 			'id': 'New Customer',
				# 			'name': 'New Customer',
				# 			'level': 2,
				# 			'columns': [],
				# 		}
				# 		lines.append(vals)
									# if 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id):
									# 	select_date = """
									# 	SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')
									# 	"""
									# 	cr= self.env.cr
									# 	cr.execute(select_date,(linex['monthly'],))
									# 	resultz= cr.fetchone()
									# 	m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 	if linex['us_id'] == None:
									# 		m_partner = "AND so.user_id IS NULL"
									# 	qry = """
									# 	WITH qry AS(
									# 	SELECT
									# 	ru.id as us_id,
									# 	INITCAP(ru.login) AS login,
									# 	date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
									# 	sum(sol.price_total) AS tot_week
									# 	FROM sale_order so
									# 	LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 	LEFT JOIN res_company rc ON rc.id = so.company_id
									# 	LEFT JOIN res_users ru ON ru.id = so.user_id
									# 	LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 	WHERE so.state = 'done'
									# 	AND so.invoice_status = 'invoiced'
									# 	AND so.date_order::DATE BETWEEN %s AND %s
									# 	"""+m_partner+"""
									# 	"""+acc_idss+"""
									# 	--"""+m_comp+"""
									# 	GROUP BY ru.id,ru.login,weekly
									# 	ORDER BY ru.login,weekly
									# 	) SELECT * FROM qry
									# 	"""
									# 	cd= self.env.cr
									# 	cd.execute(qry,(linex['monthly'],resultz))
									# 	resulty= cd.dictfetchall()
									# 	i = 1
									# 	for liney in resulty:
									# 		vals = {
									# 			'id': 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id),
									# 			'name': 'Week %s'%(i),
									# 			'level': 6,
									# 			'columns': [{},{'name':self.format_value(liney['tot_week'])}],
									# 			'trust': 'normal',
									# 			'unfoldable': True,
									# 			'parent_id': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id)
									# 		}
									# 		i=i+1
									# 		lines.append(vals)
									# 		if 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id):
									# 			select_date = """
									# 			SELECT (date %s + interval '6 Day')
									# 			"""
									# 			cr= self.env.cr
									# 			cr.execute(select_date,(liney['weekly'],))
									# 			resultv= cr.fetchone()
				
									# 			select_date = """
									# 			SELECT date_part('month', %s)
									# 			"""
									# 			cs= self.env.cr
									# 			cs.execute(select_date,(linex['monthly'],))
									# 			resultzc= cs.fetchone()
				
									# 			m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 			if linex['us_id'] == None:
									# 				m_partner = "AND so.user_id IS NULL"
									# 			qry = """
									# 			WITH qry AS(
									# 			SELECT
									# 			ru.id as us_id,
									# 			INITCAP(ru.login) AS login,
									# 			date_trunc('day', so.date_order + interval '7 hour')  AS days ,
									# 			sum(sol.price_total) AS tot_day
									# 			FROM sale_order so
									# 			LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 			LEFT JOIN res_company rc ON rc.id = so.company_id
									# 			LEFT JOIN res_users ru ON ru.id = so.user_id
									# 			LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 			WHERE so.state = 'done'
									# 			AND so.invoice_status = 'invoiced'
									# 			AND so.date_order::DATE BETWEEN %s AND %s
									# 			"""+m_partner+"""
									# 			"""+acc_idss+"""
									# 			--"""+m_comp+"""
									# 			GROUP BY ru.id,ru.login,days
									# 			ORDER BY ru.login,days
									# 			) SELECT * FROM qry
									# 			WHERE days BETWEEN %s AND %s
									# 			AND date_part('month',days) = %s
									# 			"""
									# 			cd= self.env.cr
									# 			cd.execute(qry,(self._context['date_from'],self._context['date_to'],liney['weekly'],resultv,resultzc))
									# 			resultw= cd.dictfetchall()
									# 			for linez in resultw:
									# 				vals = {
									# 					'id': 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id),
									# 					'name': '\u2005\u2007'+str(linez['days'].strftime('%d-%m-%Y')),
									# 					'level': 6,
									# 					'columns': [{},{'name':self.format_value(linez['tot_day'])}],
									# 					'trust': 'normal',
									# 					'unfoldable': True,
									# 					'parent_id': 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id)
									# 				}
									# 				lines.append(vals)
									# 				if 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id):
									# 					m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 					if linex['us_id'] == None:
									# 						m_partner = "AND so.user_id IS NULL"
									# 					qri = """
									# 					WITH qry AS(
									# 					SELECT
									# 					so.id AS so_id,
									# 					so.name AS name_so,
									# 					sum(sol.price_total) AS total,
									# 					INITCAP(ru.login) AS login
									# 					FROM sale_order so
									# 					LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 					LEFT JOIN res_company rc ON rc.id = so.company_id
									# 					LEFT JOIN res_users ru ON ru.id = so.user_id
									# 					LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 					WHERE so.state = 'done'
									# 					AND so.invoice_status = 'invoiced'
									# 					AND so.date_order::DATE = %s
									# 					"""+m_partner+"""
									# 					"""+acc_idss+"""
									# 					--"""+m_comp+"""
									# 					GROUP BY so.id,ru.login
									# 					ORDER BY ru.login
									# 					) SELECT * FROM qry
									# 					"""
									# 					cm= self.env.cr
									# 					cm.execute(qri,(linez['days'],))
									# 					resultm= cm.dictfetchall()
									# 					for linej in resultm:
									# 						vals = {
									# 							'id': 'so_%s_%s_%s_%s_%s_%s' % (linej['so_id'],linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id),
									# 							'name': '\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+str(linej['name_so']),
									# 							'level': 6,
									# 							'columns': [{},{'name':self.format_value(linej['total'])}],
									# 							'trust': 'normal',
									# 							'parent_id': 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id)
									# 						}
									# 						lines.append(vals)
			else:
				if line_id and 'leader_' in line_id or line_id and 'sales_' in line_id or line_id and 'month_' in line_id or line_id and 'week' in line_id or line_id and 'day' in line_id or line_id and 'so_' in line_id:
					# print("YESSSSSSSSSSSSSSSSSSSSS ACCCC")
					partner_id_str = line_id.split('_')[2].replace('(','').replace(')','') if '(' in line_id else line_id.split('_')[1]
					# print("PARTNER",partner_id_str)
					# sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
					domain += [('user_id','=',int(line_id.split('_')[1])),('analytic_ac_id','in',tuple(map(int, partner_id_str.split(', '))))]
					# print("DOMAINNNN", domain)
					# if line_id and 'month_' in line_id:
					#     partner_id_str = line_id.split('_')[1]
					#     sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
				if len(tuple(self.env.context['allowed_company_ids']))>1:
					m_comp = "AND so.company_id in %s" % str(tuple(self.env.context['allowed_company_ids']))
				else:
					m_comp = "AND so.company_id = %s" % str(self.env.company.id)

				leader = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search(domain)
				member = [x.name for x in leader.members]
				awal_tahun = """SELECT date_trunc('year', date(%s))::DATE"""
				cr= self.env.cr
				cr.execute(awal_tahun,(self._context['date_from'],))
				result_awal= cr.dictfetchone()
				for x in leader:
					acc_idss = "AND sol.analytic_account_so in %s" % str(tuple([y.id for y in x.analytic_ac_id])) if x.analytic_ac_id else "--AND so.user_id"
					accs_ids = tuple([y.id for y in x.analytic_ac_id])
					target = 0
					user_id = x.user_id.id
					m_sale_person = "AND so.user_id = %s" % str(self.env.user.id)
					querya = """SELECT
					ru.login AS cs_name,
					COALESCE(sum(sol.price_total),0) AS total_am,
					so.user_id AS user_id
					FROM sale_order so
					LEFT JOIN res_users ru ON ru.id = so.user_id
					LEFT JOIN sale_order_line sol ON sol.order_id = so.id
					-- WHERE so.company_id = 1
					WHERE so.state = 'done'
					AND so.invoice_status = 'invoiced'
					AND so.date_order::DATE BETWEEN %s AND %s
					"""+m_sale_person+"""
					"""+acc_idss+"""
					--"""+m_comp+"""
					GROUP BY ru.login,so.user_id
					ORDER BY cs_name"""
					cr= self.env.cr
					cr.execute(querya,(result_awal['date_trunc'],self._context['date_to']))
					# cr.execute(querya,(self._context['date_from'],self._context['date_to']))
					resulta= cr.dictfetchall()
					target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',tuple([y.id for y in x.analytic_ac_id]))]).filtered(lambda c:c.analytic == True and c.name.id == self.env.user.id and str(c.date_from) >= str(result_awal['date_trunc']) and  str(c.date_to) <= self._context['date_to'])
					if target:
						percent = (sum(x['total_am'] for x in resulta) / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
					else:
						percent = 0
					vals = {
						'id': 'leader_%s_%s' % (user_id,accs_ids),
						'name': x.name,
						'level': 2,
						'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
						{'name':self.format_value(sum([x.target for x in target]))},
						{'name':self.format_value(sum(x['total_am'] for x in resulta))},
						{'name':f"{percent:.1%}"}],
						'unfoldable': True,
						# 'unfolded': 'leader_%s' % (user_id,) in options.get('unfolded_lines'),
						'partner_id': user_id,
					}
					lines.append(vals)
					sales_person = "AND so.user_id = %s" % str(self.env.user.id)
					if 'leader_%s_%s' % (user_id,accs_ids) in options.get('unfolded_lines'):
						# print("SALEEEEPERRRR", sales_person)
						query = """SELECT
						ru.login AS cs_name,
						sum(sol.price_total) AS total_am,
						so.user_id AS user_id,
						rp.name AS s_name
						FROM sale_order so
						LEFT JOIN res_users ru ON ru.id = so.user_id
						LEFT JOIN sale_order_line sol ON sol.order_id = so.id
						LEFT JOIN res_partner rp ON rp.id = ru.partner_id
						-- WHERE so.company_id = 1
						WHERE so.state = 'done'
						AND so.invoice_status = 'invoiced'
						AND so.date_order::DATE BETWEEN %s AND %s
						"""+sales_person+"""
						"""+acc_idss+"""
						--"""+m_comp+"""
						GROUP BY ru.login,rp.name,so.user_id
						ORDER BY cs_name"""
						cr= self.env.cr
						cr.execute(query,(result_awal['date_trunc'],self._context['date_to']))
						# cr.execute(query,(self._context['date_from'],self._context['date_to']))
						results= cr.dictfetchall()
				
						for values in results:
							target = 0
							# target = self.env['wu.sales.target'].search([('name','=',values['user_id']),('date_from','>=',self._context['date_from']),('date_to','<=',self._context['date_to'])])
							target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',tuple([y.id for y in x.analytic_ac_id]))]).filtered(lambda d:d.analytic == True and d.name.id == values['user_id'] and str(d.date_from) >= str(result_awal['date_trunc']) and  str(d.date_to) <= self._context['date_to'])
							if target:
								percent = (values['total_am'] / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
							else:
								percent = 0
							vals = {
								'id': 'sales_%s_%s_%s' % (values['user_id'],user_id,accs_ids),
								'name': str(result_awal['date_trunc'].strftime('%Y')),
								'level': 2,
								'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
								{'name':self.format_value(sum([x.target for x in target]))},{'name':self.format_value(values['total_am'])},{'name':f"{percent:.1%}"}],
								'unfoldable': True,
								'trust': 'normal',
								# 'unfolded': 'sales_%s_%s' % (values['user_id'],user_id) in options.get('unfolded_lines'),
								'parent_id': 'leader_%s_%s' % (user_id,accs_ids)
							}
							lines.append(vals)
							if 'sales_%s_%s_%s' % (values['user_id'],user_id,accs_ids):
								m_partner = "AND so.user_id =%s" % str(values['user_id'])
								ms_partner = "AND name =%s" % str(values['user_id'])
								if values['user_id'] == None:
									m_partner = "AND so.user_id IS NULL"
									ms_partner = "AND name IS NULL"
								qry = """
								WITH qry AS(
								SELECT
								ru.id as us_id,
								INITCAP(ru.login) AS login,
								date_trunc('month', so.date_order + interval '7 hour')  AS monthly ,
								sum(sol.price_total) AS tot_month
								FROM sale_order so
								LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
								LEFT JOIN res_company rc ON rc.id = so.company_id
								LEFT JOIN res_users ru ON ru.id = so.user_id
								LEFT JOIN sale_order_line sol ON sol.order_id = so.id
								WHERE so.state = 'done'
								-- AND so.company_id = 1
								AND so.invoice_status = 'invoiced'
								AND so.date_order::DATE BETWEEN %s AND %s
								"""+m_partner+"""
								"""+acc_idss+"""
								--"""+m_comp+"""
								GROUP BY ru.id,ru.login,monthly
								ORDER BY ru.login,monthly
								) SELECT * FROM qry
								"""
								cd= self.env.cr
								# print("result_awal['date_trunc']",result_awal['date_trunc'])
								cd.execute(qry,(result_awal['date_trunc'],self._context['date_to']))
								resultx= cd.dictfetchall()
								for linex in resultx:
									select_date = """
									SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')::DATE
									"""
									cr= self.env.cr
									cr.execute(select_date,(linex['monthly'],))
									resulto= cr.fetchone()
									months = ''
									months=str(resulto[0].strftime('%Y-%m-%d'))
									# print('linex[monthly]',linex['monthly'])
									targetz = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',tuple([y.id for y in x.analytic_ac_id]))]).filtered(lambda d:d.analytic == True and d.name.id == values['user_id'] and str(d.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(d.date_to) <= months)
									if targetz:
										percents = (linex['tot_month'] / sum([x.target for x in targetz])) if sum([x.target for x in targetz])>0 else 0
									else:
										percents = 0
									vals = {
										'id': 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,accs_ids),
										'name': str(linex['monthly'].strftime('%B')),
										'level': 3,
										'trust': 'normal',
										'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
										{'name':self.format_value(sum([x.target for x in targetz]))},{'name':self.format_value(linex['tot_month'])},{'name':f"{percents:.1%}"}],
										# 'unfoldable': True,
										'parent_id': 'sales_%s_%s_%s' % (values['user_id'],user_id,accs_ids)
									}
									lines.append(vals)
									# if 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,accs_ids):
									# 	select_date = """
									# 	SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')
									# 	"""
									# 	cr= self.env.cr
									# 	cr.execute(select_date,(linex['monthly'],))
									# 	resultz= cr.fetchone()
									# 	print("RESULLLZZZZ", resultz)
									# 	m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 	if linex['us_id'] == None:
									# 		m_partner = "AND so.user_id IS NULL"
									# 	qry = """
									# 	WITH qry AS(
									# 	SELECT
									# 	ru.id as us_id,
									# 	INITCAP(ru.login) AS login,
									# 	date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
									# 	sum(sol.price_total) AS tot_week
									# 	FROM sale_order so
									# 	LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 	LEFT JOIN res_company rc ON rc.id = so.company_id
									# 	LEFT JOIN res_users ru ON ru.id = so.user_id
									# 	LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 	WHERE so.state = 'done'
									# 	AND so.invoice_status = 'invoiced'
									# 	AND so.date_order::DATE BETWEEN %s AND %s
									# 	"""+m_partner+"""
									# 	"""+acc_idss+"""
									# 	--"""+m_comp+"""
									# 	GROUP BY ru.id,ru.login,weekly
									# 	ORDER BY ru.login,weekly
									# 	) SELECT * FROM qry
									# 	"""
									# 	cd= self.env.cr
									# 	cd.execute(qry,(linex['monthly'],resultz))
									# 	resulty= cd.dictfetchall()
									# 	i = 1
									# 	for liney in resulty:
									# 		vals = {
									# 			'id': 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids),
									# 			'name': 'Week %s'%(i),
									# 			'level': 6,
									# 			'columns': [{},{'name':self.format_value(liney['tot_week'])}],
									# 			'trust': 'normal',
									# 			'unfoldable': True,
									# 			'parent_id': 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,accs_ids)
									# 		}
									# 		i=i+1
									# 		lines.append(vals)
									# 		if 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids):
									# 			select_date = """
									# 			SELECT (date %s + interval '6 Day')
									# 			"""
									# 			cr= self.env.cr
									# 			cr.execute(select_date,(liney['weekly'],))
									# 			resultv= cr.fetchone()
				
									# 			select_date = """
									# 			SELECT date_part('month', %s)
									# 			"""
									# 			cs= self.env.cr
									# 			cs.execute(select_date,(linex['monthly'],))
									# 			resultzc= cs.fetchone()
				
									# 			m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 			if linex['us_id'] == None:
									# 				m_partner = "AND so.user_id IS NULL"
									# 			qry = """
									# 			WITH qry AS(
									# 			SELECT
									# 			ru.id as us_id,
									# 			INITCAP(ru.login) AS login,
									# 			date_trunc('day', so.date_order + interval '7 hour')  AS days ,
									# 			sum(sol.price_total) AS tot_day
									# 			FROM sale_order so
									# 			LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 			LEFT JOIN res_company rc ON rc.id = so.company_id
									# 			LEFT JOIN res_users ru ON ru.id = so.user_id
									# 			LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 			WHERE so.state = 'done'
									# 			AND so.invoice_status = 'invoiced'
									# 			AND so.date_order::DATE BETWEEN %s AND %s
									# 			"""+m_partner+"""
									# 			"""+acc_idss+"""
									# 			--"""+m_comp+"""
									# 			GROUP BY ru.id,ru.login,days
									# 			ORDER BY ru.login,days
									# 			) SELECT * FROM qry
									# 			WHERE days BETWEEN %s AND %s
									# 			AND date_part('month',days) = %s
									# 			"""
									# 			cd= self.env.cr
									# 			cd.execute(qry,(result_awal['date_trunc'],self._context['date_to'],liney['weekly'],resultv,resultzc))
									# 			resultw= cd.dictfetchall()
									# 			for linez in resultw:
									# 				vals = {
									# 					'id': 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids),
									# 					'name': '\u2005\u2007'+str(linez['days'].strftime('%d-%m-%Y')),
									# 					'level': 6,
									# 					'columns': [{},{'name':self.format_value(linez['tot_day'])}],
									# 					'trust': 'normal',
									# 					'unfoldable': True,
									# 					'parent_id': 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids)
									# 				}
									# 				lines.append(vals)
									# 				if 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids):
									# 					m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 					if linex['us_id'] == None:
									# 						m_partner = "AND so.user_id IS NULL"
									# 					qri = """
									# 					WITH qry AS(
									# 					SELECT
									# 					so.id AS so_id,
									# 					so.name AS name_so,
									# 					sum(sol.price_total) AS total,
									# 					INITCAP(ru.login) AS login
									# 					FROM sale_order so
									# 					LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 					LEFT JOIN res_company rc ON rc.id = so.company_id
									# 					LEFT JOIN res_users ru ON ru.id = so.user_id
									# 					LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 					WHERE so.state = 'done'
									# 					AND so.invoice_status = 'invoiced'
									# 					AND so.date_order::DATE = %s
									# 					"""+m_partner+"""
									# 					"""+acc_idss+"""
									# 					--"""+m_comp+"""
									# 					GROUP BY so.id,ru.login
									# 					ORDER BY ru.login
									# 					) SELECT * FROM qry
									# 					"""
									# 					cm= self.env.cr
									# 					cm.execute(qri,(linez['days'],))
									# 					resultm= cm.dictfetchall()
									# 					for linej in resultm:
									# 						vals = {
									# 							'id': 'so_%s_%s_%s_%s_%s_%s_%s' % (linej['so_id'],linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids),
									# 							'name': '\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+str(linej['name_so']),
									# 							'level': 6,
									# 							'columns': [{},{'name':self.format_value(linej['total'])}],
									# 							'trust': 'normal',
									# 							'parent_id': 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids)
									# 						}
									# 						lines.append(vals)
			if not line_id:
				query_count_new = """
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 1
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id
				ORDER BY so.partner_id,so.date_order DESC
				
				)
				SELECT count(cs_id) FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				WHERE abc.sales_id = %s
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas
				"""
				cr= self.env.cr
				cr.execute(query_count_new,(self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self.env.user.id,self._context['date_to'],self._context['date_to']))
				result_count_new= cr.fetchone()
				query_cs_new = """
				SELECT * FROM
				(
				SELECT *
				,
				(SELECT user_id AS sales_pertama
				FROM sale_order
				WHERE id IN
				(
				(SELECT min(id)
				FROM sale_order so
				WHERE
				so.invoice_status = 'invoiced'
				AND so.partner_id = cs_id
				AND so.state = 'done'
				AND so.company_id = 1
				AND so.date_order::DATE BETWEEN end_funct AND start_max
				)))
				FROM
				(
				WITH abc AS
				(
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name,INITCAP(rp.city) AS city,so.customer_state
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 1
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id,so.customer_state
				ORDER BY so.partner_id,so.date_order DESC				
				)
				SELECT * FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				OR tgl_create_cs = (SELECT(to_char(date(tgl_order_between), 'YYYY-MM')))
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT name FROM sale_order WHERE id =
				(SELECT max(id) FROM sale_order
				WHERE partner_id = cs_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order::DATE = tgl_order_between
				))
				END AS so_sebelumnya
				FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT to_char(min(date_order)::DATE, 'YYYY-MM') FROM sale_order
				WHERE partner_id = cs_id
-- 				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				)
				END AS tgl_create_cs
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				WHERE date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas)AS datas)AS datas
				WHERE ket_customer = 'baru'
				)
				SELECT * FROM abc				
				)
				AS datas
				)AS datas
				WHERE sales_pertama = %s
				"""
				cr= self.env.cr
				cr.execute(query_cs_new,(
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self.env.user.id))
				result_cs_new= cr.dictfetchall()
				valsz = {
				'id': 'new_customer_wu',
				'name': 'New Customer (Wujud Unggul) [%s]'%(len([x['cs_id'] for x in result_cs_new])),
				'level': 2,
				'unfoldable': True,
				'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
				{'name':''},{'name':''},
				{'name':''}
				# {'name':"{:.2f}".format((len([x['cs_id'] for x in result_cs_new])/result_count_new[0])*100 if result_count_new[0]>0 else 0)+'%'}
				],
				}
				lines.append(valsz)
				if result_cs_new:
					for x in result_cs_new:
						valsx = {
						'id': 'cs_new_wu',
						'name': x['cs_name'],
						'level': 3,
						'columns': [{'name':x['name']},{'name':x['start_max']},{'name':x['so_sebelumnya']},{'name':x['tgl_order_between']},{'name':x['city']},{'name':x['customer_state']}],
						'unfoldable': False,
						'trust': 'normal',
						'parent_id': 'new_customer_wu'
						}
						lines.append(valsx)
				else:
					valsx = {
					'id': 'cs_new_wu',
					'name': '-',
					'level': 3,
					'columns': [],
					'unfoldable': False,
					'trust': 'normal',
					'parent_id': 'new_customer_wu'
					}
					lines.append(valsx)
				query_cs_old = """
				SELECT * FROM
				(
				SELECT *
				,
				(SELECT user_id AS sales_pertama
				FROM sale_order
				WHERE id IN
				(
				(SELECT min(id)
				FROM sale_order so
				WHERE
				so.invoice_status = 'invoiced'
				AND so.partner_id = cs_id
				AND so.state = 'done'
				AND so.company_id = 1
				AND so.date_order::DATE BETWEEN end_funct AND start_max
				)))
				FROM
				(
				WITH abc AS
				(
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name,INITCAP(rp.city) AS city,so.customer_state
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 1
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id,so.customer_state
				ORDER BY so.partner_id,so.date_order DESC				
				)
				SELECT * FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				OR tgl_create_cs = (SELECT(to_char(date(tgl_order_between), 'YYYY-MM')))
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT name FROM sale_order WHERE id =
				(SELECT max(id) FROM sale_order
				WHERE partner_id = cs_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order::DATE = tgl_order_between
				))
				END AS so_sebelumnya
				FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT to_char(min(date_order)::DATE, 'YYYY-MM') FROM sale_order
				WHERE partner_id = cs_id
-- 				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				)
				END AS tgl_create_cs
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				WHERE date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas)AS datas)AS datas
				WHERE ket_customer = 'lama'
				)
				SELECT * FROM abc				
				)
				AS datas
				)AS datas
				WHERE sales_pertama = %s
				"""
				cr= self.env.cr
				cr.execute(query_cs_old,(
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self.env.user.id))
				result_cs_old= cr.dictfetchall()
				valsw = {
				'id': 'old_customer_wu',
				'name': 'Old Customer (Wujud Unggul) [%s]'%(len([x['cs_id'] for x in result_cs_old])),
				'level': 2,
				'unfoldable': True,
				'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
				{'name':''},
				{'name':''}
				# {'name':''},{'name':"{:.2f}".format((len([x['cs_id'] for x in result_cs_old])/result_count_new[0])*100 if result_count_new[0]>0 else 0)+'%'}
				],
				}
				lines.append(valsw)
				if result_cs_old:
					for x in result_cs_old:
						valsx = {
						'id': 'cs_old_wu',
						'name': x['cs_name'],
						'level': 3,
						'columns': [{'name':x['name']},{'name':x['start_max']},{'name':x['so_sebelumnya']},{'name':x['tgl_order_between']},{'name':x['city']},{'name':x['customer_state']}],
						'unfoldable': False,
						'trust': 'normal',
						'parent_id': 'old_customer_wu'
						}
						lines.append(valsx)
				else:
					valsx = {
					'id': 'cs_old_wu',
					'name': '-',
					'level': 3,
					'columns': [],
					'unfoldable': False,
					'trust': 'normal',
					'parent_id': 'old_customer_wu'
					}
					lines.append(valsx)
				query_count_new_sub = """
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 2
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id
				ORDER BY so.partner_id,so.date_order DESC
				
				)
				SELECT count(cs_id) FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				WHERE abc.sales_id = %s
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas
				"""
				cr= self.env.cr
				cr.execute(query_count_new_sub,(self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self.env.user.id,self._context['date_to'],self._context['date_to']))
				result_count_new_sub= cr.fetchone()
				query_cs_sub_new = """
				SELECT * FROM
				(
				SELECT *
				,
				(SELECT user_id AS sales_pertama
				FROM sale_order
				WHERE id IN
				(
				(SELECT min(id)
				FROM sale_order so
				WHERE
				so.invoice_status = 'invoiced'
				AND so.partner_id = cs_id
				AND so.state = 'done'
				AND so.company_id = 2
				AND so.date_order::DATE BETWEEN end_funct AND start_max
				)))
				FROM
				(
				WITH abc AS
				(
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name,INITCAP(rp.city) AS city,so.customer_state
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 2
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id,so.customer_state
				ORDER BY so.partner_id,so.date_order DESC				
				)
				SELECT * FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				OR tgl_create_cs = (SELECT(to_char(date(tgl_order_between), 'YYYY-MM')))
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT name FROM sale_order WHERE id =
				(SELECT max(id) FROM sale_order
				WHERE partner_id = cs_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order::DATE = tgl_order_between
				))
				END AS so_sebelumnya
				FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT to_char(min(date_order)::DATE, 'YYYY-MM') FROM sale_order
				WHERE partner_id = cs_id
-- 				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				)
				END AS tgl_create_cs
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				WHERE date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas)AS datas)AS datas
				WHERE ket_customer = 'baru'
				)
				SELECT * FROM abc				
				)
				AS datas
				)AS datas
				WHERE sales_pertama = %s
				"""
				cr= self.env.cr
				cr.execute(query_cs_sub_new,(
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self.env.user.id))
				result_cs_sub_new= cr.dictfetchall()
				valsh = {
				'id': 'new_customer_sub',
				'name': 'New Customer (Subagio) [%s]'%(len([x['cs_id'] for x in result_cs_sub_new])),
				'level': 2,
				'unfoldable': True,
				'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
				{'name':''},{'name':''},
				{'name':''}
				# {'name':"{:.2f}".format((len([x['cs_id'] for x in result_cs_sub_new])/result_count_new_sub[0])*100 if result_count_new_sub[0]>0 else 0)+'%'}
				],
				}
				lines.append(valsh)
				if result_cs_sub_new:
					for x in result_cs_sub_new:
						valsx = {
						'id': 'cs_new_sub',
						'name': x['cs_name'],
						'level': 3,
						'columns': [{'name':x['name']},{'name':x['start_max']},{'name':x['so_sebelumnya']},{'name':x['tgl_order_between']},{'name':x['city']},{'name':x['customer_state']}],
						'unfoldable': False,
						'trust': 'normal',
						'parent_id': 'new_customer_sub'
						}
						lines.append(valsx)
				else:
					valsx = {
					'id': 'cs_new_sub',
					'name': '-',
					'level': 3,
					'columns': [],
					'unfoldable': False,
					'trust': 'normal',
					'parent_id': 'new_customer_sub'
					}
					lines.append(valsx)
				query_cs_sub_old = """
				SELECT * FROM
				(
				SELECT *
				,
				(SELECT user_id AS sales_pertama
				FROM sale_order
				WHERE id IN
				(
				(SELECT min(id)
				FROM sale_order so
				WHERE
				so.invoice_status = 'invoiced'
				AND so.partner_id = cs_id
				AND so.state = 'done'
				AND so.company_id = 2
				AND so.date_order::DATE BETWEEN end_funct AND start_max
				)))
				FROM
				(
				WITH abc AS
				(
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name,INITCAP(rp.city) AS city,so.customer_state
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 2
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id,so.customer_state
				ORDER BY so.partner_id,so.date_order DESC				
				)
				SELECT * FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				OR tgl_create_cs = (SELECT(to_char(date(tgl_order_between), 'YYYY-MM')))
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT name FROM sale_order WHERE id =
				(SELECT max(id) FROM sale_order
				WHERE partner_id = cs_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order::DATE = tgl_order_between
				))
				END AS so_sebelumnya
				FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT to_char(min(date_order)::DATE, 'YYYY-MM') FROM sale_order
				WHERE partner_id = cs_id
-- 				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				)
				END AS tgl_create_cs
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				WHERE date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas)AS datas)AS datas
				WHERE ket_customer = 'lama'
				)
				SELECT * FROM abc				
				)
				AS datas
				)AS datas
				WHERE sales_pertama = %s
				"""
				cr= self.env.cr
				cr.execute(query_cs_sub_new,(
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self.env.user.id))
				result_cs_sub_old= cr.dictfetchall()
				valsw = {
				'id': 'old_customer_sub',
				'name': 'Old Customer (Subagio) [%s]'%(len([x['cs_id'] for x in result_cs_sub_old])),
				'level': 2,
				'unfoldable': True,
				'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
				{'name':''},{'name':''},
				{'name':''}
				# {'name':"{:.2f}".format((len([x['cs_id'] for x in result_cs_sub_old])/result_count_new_sub[0])*100 if result_count_new_sub[0]>0 else 0)+'%'}
				],
				}
				lines.append(valsw)
				if result_cs_sub_old:
					for x in result_cs_sub_old:
						valsx = {
						'id': 'cs_old_sub',
						'name': x['cs_name'],
						'level': 3,
						'columns': [{'name':x['name']},{'name':x['start_max']},{'name':x['so_sebelumnya']},{'name':x['tgl_order_between']},{'name':x['city']},{'name':x['customer_state']}],
						'unfoldable': False,
						'trust': 'normal',
						'parent_id': 'old_customer_sub'
						}
						lines.append(valsx)
				else:
					valsx = {
					'id': 'cs_old_sub',
					'name': '-',
					'level': 3,
					'columns': [],
					'unfoldable': False,
					'trust': 'normal',
					'parent_id': 'old_customer_sub'
					}
					lines.append(valsx)
			return lines
		if self.env.user.has_group('wu_wz_target_pencapaian.group_target_direktur'):
			lines = []
			domain = [('active','=',True),('members','in',self.env.user.id)]
			leaders = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search(domain)
			if not [y.id for y in leaders.analytic_ac_id]:
				if line_id and 'leader_' in line_id or line_id and 'sales_' in line_id or line_id and 'month_' in line_id or line_id and 'week' in line_id or line_id and 'day' in line_id or line_id and 'so_' in line_id:
					partner_id_str = line_id.split('_')[1]
					domain += [('user_id','=',int(line_id.split('_')[1]))]
				if len(tuple(self.env.context['allowed_company_ids']))>1:
					m_comp = "AND so.company_id in %s" % str(tuple(self.env.context['allowed_company_ids']))
				else:
					m_comp = "AND so.company_id = %s" % str(self.env.company.id)

				leader = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search(domain)
				member = [x.name for x in leader.members]
				awal_tahun = """SELECT date_trunc('year', date(%s))::DATE"""
				cr= self.env.cr
				cr.execute(awal_tahun,(self._context['date_from'],))
				result_awal= cr.dictfetchone()
				for x in leader:
					acc_idss = "AND sol.analytic_account_so in %s" % str(tuple([y.id for y in x.analytic_ac_id])) if x.analytic_ac_id else "--AND so.user_id"
					target = 0
					user_id = x.user_id.id
					m_sale_person = "AND so.user_id = %s" % str(self.env.user.id)
					querya = """SELECT
					ru.login AS cs_name,
					COALESCE(sum(sol.price_total),0) AS total_am,
					so.user_id AS user_id
					FROM sale_order so
					LEFT JOIN res_users ru ON ru.id = so.user_id
					LEFT JOIN sale_order_line sol ON sol.order_id = so.id
					WHERE so.state = 'done'
					AND so.invoice_status = 'invoiced'
					AND so.date_order::DATE BETWEEN %s AND %s
					"""+m_sale_person+"""
					"""+acc_idss+"""
					--"""+m_comp+"""
					GROUP BY ru.login,so.user_id
					ORDER BY cs_name"""
					cr= self.env.cr
					cr.execute(querya,(result_awal['date_trunc'],self._context['date_to']))
					resulta= cr.dictfetchall()
					target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda c:c.analytic == False and c.name.id == self.env.user.id and str(c.date_from) >= str(result_awal['date_trunc']) and  str(c.date_to) <= self._context['date_to'] if not x.analytic_ac_id else c.analytic == True and tuple(c.analytic_ac_id.ids) == tuple([y.id for y in x.analytic_ac_id]) and c.name.id in [y.id for y in x.members] and str(c.date_from) >= str(result_awal['date_trunc']) and  str(c.date_to) <= self._context['date_to'])
					if target:
						percent = (sum(x['total_am'] for x in resulta) / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
					else:
						percent = 0
					vals = {
						'id': 'leader_%s' % (user_id,),
						'name': x.name,
						'level': 2,
						'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
						{'name':self.format_value(sum([x.target for x in target]))},
						{'name':self.format_value(sum(x['total_am'] for x in resulta))},
						{'name':f"{percent:.1%}"}],
						'unfoldable': True,
						'partner_id': user_id,
					}
					lines.append(vals)
					sales_person = "AND so.user_id = %s" % str(self.env.user.id)
					if 'leader_%s' % (user_id,) in options.get('unfolded_lines'):
						query = """SELECT
						ru.login AS cs_name,
						sum(sol.price_total) AS total_am,
						so.user_id AS user_id,
						rp.name AS s_name
						FROM sale_order so
						LEFT JOIN res_users ru ON ru.id = so.user_id
						LEFT JOIN sale_order_line sol ON sol.order_id = so.id
						LEFT JOIN res_partner rp ON rp.id = ru.partner_id
						WHERE so.state = 'done'
						AND so.invoice_status = 'invoiced'
						AND so.date_order::DATE BETWEEN %s AND %s
						"""+sales_person+"""
						"""+acc_idss+"""
						--"""+m_comp+"""
						GROUP BY ru.login,rp.name,so.user_id
						ORDER BY cs_name"""
						cr= self.env.cr
						cr.execute(query,(result_awal['date_trunc'],self._context['date_to']))
						results= cr.dictfetchall()
				
						for values in results:
							target = 0
							target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda d:d.analytic == False and d.name.id == values['user_id'] and str(d.date_from) >= str(result_awal['date_trunc']) and  str(d.date_to) <= self._context['date_to'] if not x.analytic_ac_id else d.analytic == True and tuple(d.analytic_ac_id.ids) == tuple([y.id for y in x.analytic_ac_id]) and d.name.id == values['user_id'] and str(d.date_from) >= str(result_awal['date_trunc']) and  str(d.date_to) <= self._context['date_to'])
							if target:
								percent = (values['total_am'] / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
							else:
								percent = 0
							vals = {
								'id': 'sales_%s_%s' % (values['user_id'],user_id),
								'name': str(result_awal['date_trunc'].strftime('%Y')),
								'level': 2,
								'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
								{'name':self.format_value(sum([x.target for x in target]))},{'name':self.format_value(values['total_am'])},{'name':f"{percent:.1%}"}],
								'unfoldable': True,
								'trust': 'normal',
								'parent_id': 'leader_%s' % (user_id,)
							}
							lines.append(vals)
							if 'sales_%s_%s' % (values['user_id'],user_id):
								m_partner = "AND so.user_id =%s" % str(values['user_id'])
								ms_partner = "AND name =%s" % str(values['user_id'])
								if values['user_id'] == None:
									m_partner = "AND so.user_id IS NULL"
									ms_partner = "AND name IS NULL"
								qry = """
								WITH qry AS(
								SELECT
								ru.id as us_id,
								INITCAP(ru.login) AS login,
								date_trunc('month', so.date_order + interval '7 hour')  AS monthly ,
								sum(sol.price_total) AS tot_month
								FROM sale_order so
								LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
								LEFT JOIN res_company rc ON rc.id = so.company_id
								LEFT JOIN res_users ru ON ru.id = so.user_id
								LEFT JOIN sale_order_line sol ON sol.order_id = so.id
								WHERE so.state = 'done'
								AND so.invoice_status = 'invoiced'
								AND so.date_order::DATE BETWEEN %s AND %s
								"""+m_partner+"""
								"""+acc_idss+"""
								--"""+m_comp+"""
								GROUP BY ru.id,ru.login,monthly
								ORDER BY ru.login,monthly
								) SELECT * FROM qry
								"""
								cd= self.env.cr
								cd.execute(qry,(result_awal['date_trunc'],self._context['date_to']))
								resultx= cd.dictfetchall()
								for linex in resultx:
									select_date = """
									SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')::DATE
									"""
									cr= self.env.cr
									cr.execute(select_date,(linex['monthly'],))
									resulto= cr.fetchone()
									months = ''
									months=str(resulto[0].strftime('%Y-%m-%d'))
									targetz = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda d:d.analytic == False and d.name.id == values['user_id'] and str(d.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(d.date_to) <= months if not x.analytic_ac_id else d.analytic == True and tuple(d.analytic_ac_id.ids) == tuple([y.id for y in x.analytic_ac_id]) and d.name.id == values['user_id'] and str(d.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(d.date_to) <= months)
									if targetz:
										percents = (linex['tot_month'] / sum([x.target for x in targetz])) if sum([x.target for x in targetz])>0 else 0
									else:
										percents = 0
									vals = {
										'id': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id),
										'name': str(linex['monthly'].strftime('%B')),
										'level': 3,
										'trust': 'normal',
										'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
										{'name':self.format_value(sum([x.target for x in targetz]))},{'name':self.format_value(linex['tot_month'])},{'name':f"{percents:.1%}"}],
										# 'unfoldable': True,
										'parent_id': 'sales_%s_%s' % (values['user_id'],user_id)
									}
									lines.append(vals)
				# if lines:
				# 	for x in range(1):
				# 		vals = {
				# 			'id': 'New Customer',
				# 			'name': 'New Customer',
				# 			'level': 2,
				# 			'columns': [],
				# 		}
				# 		lines.append(vals)
									# if 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id):
									# 	select_date = """
									# 	SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')
									# 	"""
									# 	cr= self.env.cr
									# 	cr.execute(select_date,(linex['monthly'],))
									# 	resultz= cr.fetchone()
									# 	m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 	if linex['us_id'] == None:
									# 		m_partner = "AND so.user_id IS NULL"
									# 	qry = """
									# 	WITH qry AS(
									# 	SELECT
									# 	ru.id as us_id,
									# 	INITCAP(ru.login) AS login,
									# 	date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
									# 	sum(sol.price_total) AS tot_week
									# 	FROM sale_order so
									# 	LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 	LEFT JOIN res_company rc ON rc.id = so.company_id
									# 	LEFT JOIN res_users ru ON ru.id = so.user_id
									# 	LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 	WHERE so.state = 'done'
									# 	AND so.invoice_status = 'invoiced'
									# 	AND so.date_order::DATE BETWEEN %s AND %s
									# 	"""+m_partner+"""
									# 	"""+acc_idss+"""
									# 	--"""+m_comp+"""
									# 	GROUP BY ru.id,ru.login,weekly
									# 	ORDER BY ru.login,weekly
									# 	) SELECT * FROM qry
									# 	"""
									# 	cd= self.env.cr
									# 	cd.execute(qry,(linex['monthly'],resultz))
									# 	resulty= cd.dictfetchall()
									# 	i = 1
									# 	for liney in resulty:
									# 		vals = {
									# 			'id': 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id),
									# 			'name': 'Week %s'%(i),
									# 			'level': 6,
									# 			'columns': [{},{'name':self.format_value(liney['tot_week'])}],
									# 			'trust': 'normal',
									# 			'unfoldable': True,
									# 			'parent_id': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id)
									# 		}
									# 		i=i+1
									# 		lines.append(vals)
									# 		if 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id):
									# 			select_date = """
									# 			SELECT (date %s + interval '6 Day')
									# 			"""
									# 			cr= self.env.cr
									# 			cr.execute(select_date,(liney['weekly'],))
									# 			resultv= cr.fetchone()
				
									# 			select_date = """
									# 			SELECT date_part('month', %s)
									# 			"""
									# 			cs= self.env.cr
									# 			cs.execute(select_date,(linex['monthly'],))
									# 			resultzc= cs.fetchone()
				
									# 			m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 			if linex['us_id'] == None:
									# 				m_partner = "AND so.user_id IS NULL"
									# 			qry = """
									# 			WITH qry AS(
									# 			SELECT
									# 			ru.id as us_id,
									# 			INITCAP(ru.login) AS login,
									# 			date_trunc('day', so.date_order + interval '7 hour')  AS days ,
									# 			sum(sol.price_total) AS tot_day
									# 			FROM sale_order so
									# 			LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 			LEFT JOIN res_company rc ON rc.id = so.company_id
									# 			LEFT JOIN res_users ru ON ru.id = so.user_id
									# 			LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 			WHERE so.state = 'done'
									# 			AND so.invoice_status = 'invoiced'
									# 			AND so.date_order::DATE BETWEEN %s AND %s
									# 			"""+m_partner+"""
									# 			"""+acc_idss+"""
									# 			--"""+m_comp+"""
									# 			GROUP BY ru.id,ru.login,days
									# 			ORDER BY ru.login,days
									# 			) SELECT * FROM qry
									# 			WHERE days BETWEEN %s AND %s
									# 			AND date_part('month',days) = %s
									# 			"""
									# 			cd= self.env.cr
									# 			cd.execute(qry,(self._context['date_from'],self._context['date_to'],liney['weekly'],resultv,resultzc))
									# 			resultw= cd.dictfetchall()
									# 			for linez in resultw:
									# 				vals = {
									# 					'id': 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id),
									# 					'name': '\u2005\u2007'+str(linez['days'].strftime('%d-%m-%Y')),
									# 					'level': 6,
									# 					'columns': [{},{'name':self.format_value(linez['tot_day'])}],
									# 					'trust': 'normal',
									# 					'unfoldable': True,
									# 					'parent_id': 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id)
									# 				}
									# 				lines.append(vals)
									# 				if 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id):
									# 					m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 					if linex['us_id'] == None:
									# 						m_partner = "AND so.user_id IS NULL"
									# 					qri = """
									# 					WITH qry AS(
									# 					SELECT
									# 					so.id AS so_id,
									# 					so.name AS name_so,
									# 					sum(sol.price_total) AS total,
									# 					INITCAP(ru.login) AS login
									# 					FROM sale_order so
									# 					LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 					LEFT JOIN res_company rc ON rc.id = so.company_id
									# 					LEFT JOIN res_users ru ON ru.id = so.user_id
									# 					LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 					WHERE so.state = 'done'
									# 					AND so.invoice_status = 'invoiced'
									# 					AND so.date_order::DATE = %s
									# 					"""+m_partner+"""
									# 					"""+acc_idss+"""
									# 					--"""+m_comp+"""
									# 					GROUP BY so.id,ru.login
									# 					ORDER BY ru.login
									# 					) SELECT * FROM qry
									# 					"""
									# 					cm= self.env.cr
									# 					cm.execute(qri,(linez['days'],))
									# 					resultm= cm.dictfetchall()
									# 					for linej in resultm:
									# 						vals = {
									# 							'id': 'so_%s_%s_%s_%s_%s_%s' % (linej['so_id'],linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id),
									# 							'name': '\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+str(linej['name_so']),
									# 							'level': 6,
									# 							'columns': [{},{'name':self.format_value(linej['total'])}],
									# 							'trust': 'normal',
									# 							'parent_id': 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id)
									# 						}
									# 						lines.append(vals)
			else:
				if line_id and 'leader_' in line_id or line_id and 'sales_' in line_id or line_id and 'month_' in line_id or line_id and 'week' in line_id or line_id and 'day' in line_id or line_id and 'so_' in line_id:
					# print("YESSSSSSSSSSSSSSSSSSSSS ACCCC")
					partner_id_str = line_id.split('_')[2].replace('(','').replace(')','') if '(' in line_id else line_id.split('_')[1]
					# print("PARTNER",partner_id_str)
					# sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
					domain += [('user_id','=',int(line_id.split('_')[1])),('analytic_ac_id','in',tuple(map(int, partner_id_str.split(', '))))]
					# print("DOMAINNNN", domain)
					# if line_id and 'month_' in line_id:
					#     partner_id_str = line_id.split('_')[1]
					#     sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
				if len(tuple(self.env.context['allowed_company_ids']))>1:
					m_comp = "AND so.company_id in %s" % str(tuple(self.env.context['allowed_company_ids']))
				else:
					m_comp = "AND so.company_id = %s" % str(self.env.company.id)

				leader = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search(domain)
				member = [x.name for x in leader.members]
				awal_tahun = """SELECT date_trunc('year', date(%s))::DATE"""
				cr= self.env.cr
				cr.execute(awal_tahun,(self._context['date_from'],))
				result_awal= cr.dictfetchone()
				for x in leader:
					acc_idss = "AND sol.analytic_account_so in %s" % str(tuple([y.id for y in x.analytic_ac_id])) if x.analytic_ac_id else "--AND so.user_id"
					accs_ids = tuple([y.id for y in x.analytic_ac_id])
					target = 0
					user_id = x.user_id.id
					m_sale_person = "AND so.user_id = %s" % str(self.env.user.id)
					querya = """SELECT
					ru.login AS cs_name,
					COALESCE(sum(sol.price_total),0) AS total_am,
					so.user_id AS user_id
					FROM sale_order so
					LEFT JOIN res_users ru ON ru.id = so.user_id
					LEFT JOIN sale_order_line sol ON sol.order_id = so.id
					-- WHERE so.company_id = 1
					WHERE so.state = 'done'
					AND so.invoice_status = 'invoiced'
					AND so.date_order::DATE BETWEEN %s AND %s
					"""+m_sale_person+"""
					"""+acc_idss+"""
					--"""+m_comp+"""
					GROUP BY ru.login,so.user_id
					ORDER BY cs_name"""
					cr= self.env.cr
					cr.execute(querya,(result_awal['date_trunc'],self._context['date_to']))
					# cr.execute(querya,(self._context['date_from'],self._context['date_to']))
					resulta= cr.dictfetchall()
					target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',tuple([y.id for y in x.analytic_ac_id]))]).filtered(lambda c:c.analytic == True and c.name.id == self.env.user.id and str(c.date_from) >= str(result_awal['date_trunc']) and  str(c.date_to) <= self._context['date_to'])
					if target:
						percent = (sum(x['total_am'] for x in resulta) / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
					else:
						percent = 0
					vals = {
						'id': 'leader_%s_%s' % (user_id,accs_ids),
						'name': x.name,
						'level': 2,
						'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
						{'name':self.format_value(sum([x.target for x in target]))},
						{'name':self.format_value(sum(x['total_am'] for x in resulta))},
						{'name':f"{percent:.1%}"}],
						'unfoldable': True,
						# 'unfolded': 'leader_%s' % (user_id,) in options.get('unfolded_lines'),
						'partner_id': user_id,
					}
					lines.append(vals)
					sales_person = "AND so.user_id = %s" % str(self.env.user.id)
					if 'leader_%s_%s' % (user_id,accs_ids) in options.get('unfolded_lines'):
						# print("SALEEEEPERRRR", sales_person)
						query = """SELECT
						ru.login AS cs_name,
						sum(sol.price_total) AS total_am,
						so.user_id AS user_id,
						rp.name AS s_name
						FROM sale_order so
						LEFT JOIN res_users ru ON ru.id = so.user_id
						LEFT JOIN sale_order_line sol ON sol.order_id = so.id
						LEFT JOIN res_partner rp ON rp.id = ru.partner_id
						-- WHERE so.company_id = 1
						WHERE so.state = 'done'
						AND so.invoice_status = 'invoiced'
						AND so.date_order::DATE BETWEEN %s AND %s
						"""+sales_person+"""
						"""+acc_idss+"""
						--"""+m_comp+"""
						GROUP BY ru.login,rp.name,so.user_id
						ORDER BY cs_name"""
						cr= self.env.cr
						cr.execute(query,(result_awal['date_trunc'],self._context['date_to']))
						# cr.execute(query,(self._context['date_from'],self._context['date_to']))
						results= cr.dictfetchall()
				
						for values in results:
							target = 0
							# target = self.env['wu.sales.target'].search([('name','=',values['user_id']),('date_from','>=',self._context['date_from']),('date_to','<=',self._context['date_to'])])
							target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',tuple([y.id for y in x.analytic_ac_id]))]).filtered(lambda d:d.analytic == True and d.name.id == values['user_id'] and str(d.date_from) >= str(result_awal['date_trunc']) and  str(d.date_to) <= self._context['date_to'])
							if target:
								percent = (values['total_am'] / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
							else:
								percent = 0
							vals = {
								'id': 'sales_%s_%s_%s' % (values['user_id'],user_id,accs_ids),
								'name': str(result_awal['date_trunc'].strftime('%Y')),
								'level': 2,
								'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
								{'name':self.format_value(sum([x.target for x in target]))},{'name':self.format_value(values['total_am'])},{'name':f"{percent:.1%}"}],
								'unfoldable': True,
								'trust': 'normal',
								# 'unfolded': 'sales_%s_%s' % (values['user_id'],user_id) in options.get('unfolded_lines'),
								'parent_id': 'leader_%s_%s' % (user_id,accs_ids)
							}
							lines.append(vals)
							if 'sales_%s_%s_%s' % (values['user_id'],user_id,accs_ids):
								m_partner = "AND so.user_id =%s" % str(values['user_id'])
								ms_partner = "AND name =%s" % str(values['user_id'])
								if values['user_id'] == None:
									m_partner = "AND so.user_id IS NULL"
									ms_partner = "AND name IS NULL"
								qry = """
								WITH qry AS(
								SELECT
								ru.id as us_id,
								INITCAP(ru.login) AS login,
								date_trunc('month', so.date_order + interval '7 hour')  AS monthly ,
								sum(sol.price_total) AS tot_month
								FROM sale_order so
								LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
								LEFT JOIN res_company rc ON rc.id = so.company_id
								LEFT JOIN res_users ru ON ru.id = so.user_id
								LEFT JOIN sale_order_line sol ON sol.order_id = so.id
								WHERE so.state = 'done'
								-- AND so.company_id = 1
								AND so.invoice_status = 'invoiced'
								AND so.date_order::DATE BETWEEN %s AND %s
								"""+m_partner+"""
								"""+acc_idss+"""
								--"""+m_comp+"""
								GROUP BY ru.id,ru.login,monthly
								ORDER BY ru.login,monthly
								) SELECT * FROM qry
								"""
								cd= self.env.cr
								# print("result_awal['date_trunc']",result_awal['date_trunc'])
								cd.execute(qry,(result_awal['date_trunc'],self._context['date_to']))
								resultx= cd.dictfetchall()
								for linex in resultx:
									select_date = """
									SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')::DATE
									"""
									cr= self.env.cr
									cr.execute(select_date,(linex['monthly'],))
									resulto= cr.fetchone()
									months = ''
									months=str(resulto[0].strftime('%Y-%m-%d'))
									# print('linex[monthly]',linex['monthly'])
									targetz = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',tuple([y.id for y in x.analytic_ac_id]))]).filtered(lambda d:d.analytic == True and d.name.id == values['user_id'] and str(d.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(d.date_to) <= months)
									if targetz:
										percents = (linex['tot_month'] / sum([x.target for x in targetz])) if sum([x.target for x in targetz])>0 else 0
									else:
										percents = 0
									vals = {
										'id': 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,accs_ids),
										'name': str(linex['monthly'].strftime('%B')),
										'level': 3,
										'trust': 'normal',
										'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
										{'name':self.format_value(sum([x.target for x in targetz]))},{'name':self.format_value(linex['tot_month'])},{'name':f"{percents:.1%}"}],
										# 'unfoldable': True,
										'parent_id': 'sales_%s_%s_%s' % (values['user_id'],user_id,accs_ids)
									}
									lines.append(vals)
									# if 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,accs_ids):
									# 	select_date = """
									# 	SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')
									# 	"""
									# 	cr= self.env.cr
									# 	cr.execute(select_date,(linex['monthly'],))
									# 	resultz= cr.fetchone()
									# 	print("RESULLLZZZZ", resultz)
									# 	m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 	if linex['us_id'] == None:
									# 		m_partner = "AND so.user_id IS NULL"
									# 	qry = """
									# 	WITH qry AS(
									# 	SELECT
									# 	ru.id as us_id,
									# 	INITCAP(ru.login) AS login,
									# 	date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
									# 	sum(sol.price_total) AS tot_week
									# 	FROM sale_order so
									# 	LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 	LEFT JOIN res_company rc ON rc.id = so.company_id
									# 	LEFT JOIN res_users ru ON ru.id = so.user_id
									# 	LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 	WHERE so.state = 'done'
									# 	AND so.invoice_status = 'invoiced'
									# 	AND so.date_order::DATE BETWEEN %s AND %s
									# 	"""+m_partner+"""
									# 	"""+acc_idss+"""
									# 	--"""+m_comp+"""
									# 	GROUP BY ru.id,ru.login,weekly
									# 	ORDER BY ru.login,weekly
									# 	) SELECT * FROM qry
									# 	"""
									# 	cd= self.env.cr
									# 	cd.execute(qry,(linex['monthly'],resultz))
									# 	resulty= cd.dictfetchall()
									# 	i = 1
									# 	for liney in resulty:
									# 		vals = {
									# 			'id': 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids),
									# 			'name': 'Week %s'%(i),
									# 			'level': 6,
									# 			'columns': [{},{'name':self.format_value(liney['tot_week'])}],
									# 			'trust': 'normal',
									# 			'unfoldable': True,
									# 			'parent_id': 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,accs_ids)
									# 		}
									# 		i=i+1
									# 		lines.append(vals)
									# 		if 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids):
									# 			select_date = """
									# 			SELECT (date %s + interval '6 Day')
									# 			"""
									# 			cr= self.env.cr
									# 			cr.execute(select_date,(liney['weekly'],))
									# 			resultv= cr.fetchone()
				
									# 			select_date = """
									# 			SELECT date_part('month', %s)
									# 			"""
									# 			cs= self.env.cr
									# 			cs.execute(select_date,(linex['monthly'],))
									# 			resultzc= cs.fetchone()
				
									# 			m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 			if linex['us_id'] == None:
									# 				m_partner = "AND so.user_id IS NULL"
									# 			qry = """
									# 			WITH qry AS(
									# 			SELECT
									# 			ru.id as us_id,
									# 			INITCAP(ru.login) AS login,
									# 			date_trunc('day', so.date_order + interval '7 hour')  AS days ,
									# 			sum(sol.price_total) AS tot_day
									# 			FROM sale_order so
									# 			LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 			LEFT JOIN res_company rc ON rc.id = so.company_id
									# 			LEFT JOIN res_users ru ON ru.id = so.user_id
									# 			LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 			WHERE so.state = 'done'
									# 			AND so.invoice_status = 'invoiced'
									# 			AND so.date_order::DATE BETWEEN %s AND %s
									# 			"""+m_partner+"""
									# 			"""+acc_idss+"""
									# 			--"""+m_comp+"""
									# 			GROUP BY ru.id,ru.login,days
									# 			ORDER BY ru.login,days
									# 			) SELECT * FROM qry
									# 			WHERE days BETWEEN %s AND %s
									# 			AND date_part('month',days) = %s
									# 			"""
									# 			cd= self.env.cr
									# 			cd.execute(qry,(result_awal['date_trunc'],self._context['date_to'],liney['weekly'],resultv,resultzc))
									# 			resultw= cd.dictfetchall()
									# 			for linez in resultw:
									# 				vals = {
									# 					'id': 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids),
									# 					'name': '\u2005\u2007'+str(linez['days'].strftime('%d-%m-%Y')),
									# 					'level': 6,
									# 					'columns': [{},{'name':self.format_value(linez['tot_day'])}],
									# 					'trust': 'normal',
									# 					'unfoldable': True,
									# 					'parent_id': 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids)
									# 				}
									# 				lines.append(vals)
									# 				if 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids):
									# 					m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 					if linex['us_id'] == None:
									# 						m_partner = "AND so.user_id IS NULL"
									# 					qri = """
									# 					WITH qry AS(
									# 					SELECT
									# 					so.id AS so_id,
									# 					so.name AS name_so,
									# 					sum(sol.price_total) AS total,
									# 					INITCAP(ru.login) AS login
									# 					FROM sale_order so
									# 					LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 					LEFT JOIN res_company rc ON rc.id = so.company_id
									# 					LEFT JOIN res_users ru ON ru.id = so.user_id
									# 					LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 					WHERE so.state = 'done'
									# 					AND so.invoice_status = 'invoiced'
									# 					AND so.date_order::DATE = %s
									# 					"""+m_partner+"""
									# 					"""+acc_idss+"""
									# 					--"""+m_comp+"""
									# 					GROUP BY so.id,ru.login
									# 					ORDER BY ru.login
									# 					) SELECT * FROM qry
									# 					"""
									# 					cm= self.env.cr
									# 					cm.execute(qri,(linez['days'],))
									# 					resultm= cm.dictfetchall()
									# 					for linej in resultm:
									# 						vals = {
									# 							'id': 'so_%s_%s_%s_%s_%s_%s_%s' % (linej['so_id'],linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids),
									# 							'name': '\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+str(linej['name_so']),
									# 							'level': 6,
									# 							'columns': [{},{'name':self.format_value(linej['total'])}],
									# 							'trust': 'normal',
									# 							'parent_id': 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids)
									# 						}
									# 						lines.append(vals)
			if not line_id:
				query_count_new = """
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 1
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id
				ORDER BY so.partner_id,so.date_order DESC
				
				)
				SELECT count(cs_id) FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				--AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				WHERE
				date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas
				"""
				cr= self.env.cr
				cr.execute(query_count_new,(self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to']))
				result_count_new= cr.fetchone()
				query_cs_new = """
				SELECT * FROM
				(
				SELECT *
				,
				(SELECT user_id AS sales_pertama
				FROM sale_order
				WHERE id IN
				(
				(SELECT min(id)
				FROM sale_order so
				WHERE
				so.invoice_status = 'invoiced'
				AND so.partner_id = cs_id
				AND so.state = 'done'
				AND so.company_id = 1
				AND so.date_order::DATE BETWEEN end_funct AND start_max
				)))
				FROM
				(
				WITH abc AS
				(
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name,INITCAP(rp.city) AS city,so.customer_state
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 1
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id,so.customer_state
				ORDER BY so.partner_id,so.date_order DESC				
				)
				SELECT * FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				OR tgl_create_cs = (SELECT(to_char(date(tgl_order_between), 'YYYY-MM')))
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT name FROM sale_order WHERE id =
				(SELECT max(id) FROM sale_order
				WHERE partner_id = cs_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order::DATE = tgl_order_between
				))
				END AS so_sebelumnya
				FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT to_char(min(date_order)::DATE, 'YYYY-MM') FROM sale_order
				WHERE partner_id = cs_id
-- 				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				)
				END AS tgl_create_cs
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				--AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				-- WHERE abc.sales_id
				WHERE
				date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas)AS datas)AS datas
				WHERE ket_customer = 'baru'
				)
				SELECT * FROM abc				
				)
				AS datas
				)AS datas
				"""
				cr= self.env.cr
				cr.execute(query_cs_new,(
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to']
					))
				result_cs_new= cr.dictfetchall()
				valsz = {
				'id': 'new_customer_wu',
				'name': 'New Customer (Wujud Unggul) [%s]'%(len([x['cs_id'] for x in result_cs_new])),
				'level': 2,
				'unfoldable': True,
				'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
				{'name':''},{'name':''},
				{'name':''}
				# {'name':"{:.2f}".format((len([x['cs_id'] for x in result_cs_new])/result_count_new[0])*100 if result_count_new[0]>0 else 0)+'%'}
				],
				}
				lines.append(valsz)
				if result_cs_new:
					for x in result_cs_new:
						valsx = {
						'id': 'cs_new_wu',
						'name': x['cs_name'],
						'level': 3,
						'columns': [{'name':x['name']},{'name':x['start_max']},{'name':x['so_sebelumnya']},{'name':x['tgl_order_between']},{'name':x['city']},{'name':x['customer_state']}],
						'unfoldable': False,
						'trust': 'normal',
						'parent_id': 'new_customer_wu'
						}
						lines.append(valsx)
				else:
					valsx = {
					'id': 'cs_new_wu',
					'name': '-',
					'level': 3,
					'columns': [],
					'unfoldable': False,
					'trust': 'normal',
					'parent_id': 'new_customer_wu'
					}
					lines.append(valsx)
				query_cs_old = """
				SELECT * FROM
				(
				SELECT *
				,
				(SELECT user_id AS sales_pertama
				FROM sale_order
				WHERE id IN
				(
				(SELECT min(id)
				FROM sale_order so
				WHERE
				so.invoice_status = 'invoiced'
				AND so.partner_id = cs_id
				AND so.state = 'done'
				AND so.company_id = 1
				AND so.date_order::DATE BETWEEN end_funct AND start_max
				)))
				FROM
				(
				WITH abc AS
				(
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name,INITCAP(rp.city) AS city,so.customer_state
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 1
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id,so.customer_state
				ORDER BY so.partner_id,so.date_order DESC				
				)
				SELECT * FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				OR tgl_create_cs = (SELECT(to_char(date(tgl_order_between), 'YYYY-MM')))
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT name FROM sale_order WHERE id =
				(SELECT max(id) FROM sale_order
				WHERE partner_id = cs_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order::DATE = tgl_order_between
				))
				END AS so_sebelumnya
				FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT to_char(min(date_order)::DATE, 'YYYY-MM') FROM sale_order
				WHERE partner_id = cs_id
-- 				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				)
				END AS tgl_create_cs
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				--AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				-- WHERE abc.sales_id
				WHERE
				date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas)AS datas)AS datas
				WHERE ket_customer = 'lama'
				)
				SELECT * FROM abc				
				)
				AS datas
				)AS datas
				"""
				cr= self.env.cr
				cr.execute(query_cs_old,(
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to']
					))
				result_cs_old= cr.dictfetchall()
				valsw = {
				'id': 'old_customer_wu',
				'name': 'Old Customer (Wujud Unggul) [%s]'%(len([x['cs_id'] for x in result_cs_old])),
				'level': 2,
				'unfoldable': True,
				'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
				{'name':''},{'name':''},
				{'name':''}
				# {'name':"{:.2f}".format((len([x['cs_id'] for x in result_cs_old])/result_count_new[0])*100 if result_count_new[0]>0 else 0)+'%'}
				],
				}
				lines.append(valsw)
				if result_cs_old:
					for x in result_cs_old:
						valsx = {
						'id': 'cs_old_wu',
						'name': x['cs_name'],
						'level': 3,
						'columns': [{'name':x['name']},{'name':x['start_max']},{'name':x['so_sebelumnya']},{'name':x['tgl_order_between']},{'name':x['city']},{'name':x['customer_state']}],
						'unfoldable': False,
						'trust': 'normal',
						'parent_id': 'old_customer_wu'
						}
						lines.append(valsx)
				else:
					valsx = {
					'id': 'cs_old_wu',
					'name': '-',
					'level': 3,
					'columns': [],
					'unfoldable': False,
					'trust': 'normal',
					'parent_id': 'old_customer_wu'
					}
					lines.append(valsx)
				query_count_new_sub = """
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 2
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id
				ORDER BY so.partner_id,so.date_order DESC
				
				)
				SELECT count(cs_id) FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				--AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				WHERE
				date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas
				"""
				cr= self.env.cr
				cr.execute(query_count_new_sub,(self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to']))
				result_count_new_sub= cr.fetchone()
				query_cs_sub_new = """
				SELECT * FROM
				(
				SELECT *
				,
				(SELECT user_id AS sales_pertama
				FROM sale_order
				WHERE id IN
				(
				(SELECT min(id)
				FROM sale_order so
				WHERE
				so.invoice_status = 'invoiced'
				AND so.partner_id = cs_id
				AND so.state = 'done'
				AND so.company_id = 2
				AND so.date_order::DATE BETWEEN end_funct AND start_max
				)))
				FROM
				(
				WITH abc AS
				(
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name,INITCAP(rp.city) AS city,so.customer_state
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 2
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id,so.customer_state
				ORDER BY so.partner_id,so.date_order DESC				
				)
				SELECT * FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				OR tgl_create_cs = (SELECT(to_char(date(tgl_order_between), 'YYYY-MM')))
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT name FROM sale_order WHERE id =
				(SELECT max(id) FROM sale_order
				WHERE partner_id = cs_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order::DATE = tgl_order_between
				))
				END AS so_sebelumnya
				FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT to_char(min(date_order)::DATE, 'YYYY-MM') FROM sale_order
				WHERE partner_id = cs_id
-- 				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				)
				END AS tgl_create_cs
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				--AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				-- WHERE abc.sales_id
				WHERE
				date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas)AS datas)AS datas
				WHERE ket_customer = 'baru'
				)
				SELECT * FROM abc				
				)
				AS datas
				)AS datas
				"""
				cr= self.env.cr
				cr.execute(query_cs_sub_new,(
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to']
					))
				result_cs_sub_new= cr.dictfetchall()
				valsh = {
				'id': 'new_customer_sub',
				'name': 'New Customer (Subagio) [%s]'%(len([x['cs_id'] for x in result_cs_sub_new])),
				'level': 2,
				'unfoldable': True,
				'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
				{'name':''},{'name':''},
				{'name':''}
				# {'name':"{:.2f}".format((len([x['cs_id'] for x in result_cs_sub_new])/result_count_new_sub[0])*100 if result_count_new_sub[0]>0 else 0)+'%'}
				],
				}
				lines.append(valsh)
				if result_cs_sub_new:
					for x in result_cs_sub_new:
						valsx = {
						'id': 'cs_new_sub',
						'name': x['cs_name'],
						'level': 3,
						'columns': [{'name':x['name']},{'name':x['start_max']},{'name':x['so_sebelumnya']},{'name':x['tgl_order_between']},{'name':x['city']},{'name':x['customer_state']}],
						'unfoldable': False,
						'trust': 'normal',
						'parent_id': 'new_customer_sub'
						}
						lines.append(valsx)
				else:
					valsx = {
					'id': 'cs_new_sub',
					'name': '-',
					'level': 3,
					'columns': [],
					'unfoldable': False,
					'trust': 'normal',
					'parent_id': 'new_customer_sub'
					}
					lines.append(valsx)
				query_cs_sub_old = """
				SELECT * FROM
				(
				SELECT *
				,
				(SELECT user_id AS sales_pertama
				FROM sale_order
				WHERE id IN
				(
				(SELECT min(id)
				FROM sale_order so
				WHERE
				so.invoice_status = 'invoiced'
				AND so.partner_id = cs_id
				AND so.state = 'done'
				AND so.company_id = 2
				AND so.date_order::DATE BETWEEN end_funct AND start_max
				)))
				FROM
				(
				WITH abc AS
				(
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name,INITCAP(rp.city) AS city,so.customer_state
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 2
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id,so.customer_state
				ORDER BY so.partner_id,so.date_order DESC				
				)
				SELECT * FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				OR tgl_create_cs = (SELECT(to_char(date(tgl_order_between), 'YYYY-MM')))
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT name FROM sale_order WHERE id =
				(SELECT max(id) FROM sale_order
				WHERE partner_id = cs_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order::DATE = tgl_order_between
				))
				END AS so_sebelumnya
				FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT to_char(min(date_order)::DATE, 'YYYY-MM') FROM sale_order
				WHERE partner_id = cs_id
-- 				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				)
				END AS tgl_create_cs
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				--AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				-- WHERE abc.sales_id
				WHERE
				date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas)AS datas)AS datas
				WHERE ket_customer = 'lama'
				)
				SELECT * FROM abc				
				)
				AS datas
				)AS datas
				"""
				cr= self.env.cr
				cr.execute(query_cs_sub_old,(
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to'],
					self._context['date_to']
					))
				result_cs_sub_old= cr.dictfetchall()
				valsw = {
				'id': 'old_customer_sub',
				'name': 'Old Customer (Subagio) [%s]'%(len([x['cs_id'] for x in result_cs_sub_old])),
				'level': 2,
				'unfoldable': True,
				'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
				{'name':''},{'name':''},
				{'name':''}
				# {'name':"{:.2f}".format((len([x['cs_id'] for x in result_cs_sub_old])/result_count_new_sub[0])*100 if result_count_new_sub[0]>0 else 0)+'%'}
				],
				}
				lines.append(valsw)
				if result_cs_sub_old:
					for x in result_cs_sub_old:
						valsx = {
						'id': 'cs_old_sub',
						'name': x['cs_name'],
						'level': 3,
						'columns': [{'name':x['name']},{'name':x['start_max']},{'name':x['so_sebelumnya']},{'name':x['tgl_order_between']},{'name':x['city']},{'name':x['customer_state']}],
						'unfoldable': False,
						'trust': 'normal',
						'parent_id': 'old_customer_sub'
						}
						lines.append(valsx)
				else:
					valsx = {
					'id': 'cs_old_sub',
					'name': '-',
					'level': 3,
					'columns': [],
					'unfoldable': False,
					'trust': 'normal',
					'parent_id': 'old_customer_sub'
					}
					lines.append(valsx)
			return lines
		if self.env.user.has_group('wu_wz_target_pencapaian.group_target_manager'):
			lines = []
			domain = [('active','=',True),('members','in',self.env.user.id)]
			leaders = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search(domain)
			if not [y.id for y in leaders.analytic_ac_id]:
				if line_id and 'leader_' in line_id or line_id and 'sales_' in line_id or line_id and 'month_' in line_id or line_id and 'week' in line_id or line_id and 'day' in line_id or line_id and 'so_' in line_id:
					partner_id_str = line_id.split('_')[1]
					domain += [('user_id','=',int(line_id.split('_')[1]))]
				if len(tuple(self.env.context['allowed_company_ids']))>1:
					m_comp = "AND so.company_id in %s" % str(tuple(self.env.context['allowed_company_ids']))
				else:
					m_comp = "AND so.company_id = %s" % str(self.env.company.id)

				leader = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search(domain)
				member = [x.name for x in leader.members]
				awal_tahun = """SELECT date_trunc('year', date(%s))::DATE"""
				cr= self.env.cr
				cr.execute(awal_tahun,(self._context['date_from'],))
				result_awal= cr.dictfetchone()
				for x in leader:
					acc_idss = "AND sol.analytic_account_so in %s" % str(tuple([y.id for y in x.analytic_ac_id])) if x.analytic_ac_id else "--AND so.user_id"
					target = 0
					user_id = x.user_id.id
					m_sale_person = "AND so.user_id in %s" % str(tuple([y.id for y in x.members])) if len([y.id for y in x.members])>1 else "AND so.user_id = %s" % str([y.id for y in x.members][0])
					querya = """SELECT
					ru.login AS cs_name,
					COALESCE(sum(sol.price_total),0) AS total_am,
					so.user_id AS user_id
					FROM sale_order so
					LEFT JOIN res_users ru ON ru.id = so.user_id
					LEFT JOIN sale_order_line sol ON sol.order_id = so.id
					WHERE so.state = 'done'
					AND so.invoice_status = 'invoiced'
					AND so.date_order::DATE BETWEEN %s AND %s
					"""+m_sale_person+"""
					"""+acc_idss+"""
					--"""+m_comp+"""
					GROUP BY ru.login,so.user_id
					ORDER BY cs_name"""
					cr= self.env.cr
					cr.execute(querya,(result_awal['date_trunc'],self._context['date_to']))
					resulta= cr.dictfetchall()
					target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda c:c.analytic == False and c.name.id in [y.id for y in x.members] and str(c.date_from) >= str(result_awal['date_trunc']) and  str(c.date_to) <= self._context['date_to'] if not x.analytic_ac_id else c.analytic == True and tuple(c.analytic_ac_id.ids) == tuple([y.id for y in x.analytic_ac_id]) and c.name.id in [y.id for y in x.members] and str(c.date_from) >= str(result_awal['date_trunc']) and  str(c.date_to) <= self._context['date_to'])
					if target:
						percent = (sum(x['total_am'] for x in resulta) / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
					else:
						percent = 0
					vals = {
						'id': 'leader_%s' % (user_id,),
						'name': x.name,
						'level': 2,
						'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
						{'name':self.format_value(sum([x.target for x in target]))},
						{'name':self.format_value(sum(x['total_am'] for x in resulta))},
						{'name':f"{percent:.1%}"}],
						'unfoldable': True,
						'partner_id': user_id,
					}
					lines.append(vals)
					sales_person = "AND so.user_id in %s" % str(tuple([y.id for y in x.members])) if len([y.id for y in x.members])>1 else "AND so.user_id = %s" % str([y.id for y in x.members][0])
					if 'leader_%s' % (user_id,) in options.get('unfolded_lines'):
						query = """SELECT
						ru.login AS cs_name,
						sum(sol.price_total) AS total_am,
						so.user_id AS user_id,
						rp.name AS s_name
						FROM sale_order so
						LEFT JOIN res_users ru ON ru.id = so.user_id
						LEFT JOIN sale_order_line sol ON sol.order_id = so.id
						LEFT JOIN res_partner rp ON rp.id = ru.partner_id
						WHERE so.state = 'done'
						AND so.invoice_status = 'invoiced'
						AND so.date_order::DATE BETWEEN %s AND %s
						"""+sales_person+"""
						"""+acc_idss+"""
						--"""+m_comp+"""
						GROUP BY ru.login,rp.name,so.user_id
						ORDER BY cs_name"""
						cr= self.env.cr
						cr.execute(query,(result_awal['date_trunc'],self._context['date_to']))
						results= cr.dictfetchall()
				
						for values in results:
							target = 0
							target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda d:d.analytic == False and d.name.id == values['user_id'] and str(d.date_from) >= str(result_awal['date_trunc']) and  str(d.date_to) <= self._context['date_to'] if not x.analytic_ac_id else d.analytic == True and tuple(d.analytic_ac_id.ids) == tuple([y.id for y in x.analytic_ac_id]) and d.name.id == values['user_id'] and str(d.date_from) >= str(result_awal['date_trunc']) and  str(d.date_to) <= self._context['date_to'])
							if target:
								percent = (values['total_am'] / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
							else:
								percent = 0
							vals = {
								'id': 'sales_%s_%s' % (values['user_id'],user_id),
								'name': '%s - %s'%(values['s_name'],str(result_awal['date_trunc'].strftime('%Y'))),
								'level': 2,
								'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
								{'name':self.format_value(sum([x.target for x in target]))},{'name':self.format_value(values['total_am'])},{'name':f"{percent:.1%}"}],
								'unfoldable': True,
								'trust': 'normal',
								'parent_id': 'leader_%s' % (user_id,)
							}
							lines.append(vals)
							if 'sales_%s_%s' % (values['user_id'],user_id):
								m_partner = "AND so.user_id =%s" % str(values['user_id'])
								ms_partner = "AND name =%s" % str(values['user_id'])
								if values['user_id'] == None:
									m_partner = "AND so.user_id IS NULL"
									ms_partner = "AND name IS NULL"
								qry = """
								WITH qry AS(
								SELECT
								ru.id as us_id,
								INITCAP(ru.login) AS login,
								date_trunc('month', so.date_order + interval '7 hour')  AS monthly ,
								sum(sol.price_total) AS tot_month
								FROM sale_order so
								LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
								LEFT JOIN res_company rc ON rc.id = so.company_id
								LEFT JOIN res_users ru ON ru.id = so.user_id
								LEFT JOIN sale_order_line sol ON sol.order_id = so.id
								WHERE so.state = 'done'
								AND so.invoice_status = 'invoiced'
								AND so.date_order::DATE BETWEEN %s AND %s
								"""+m_partner+"""
								"""+acc_idss+"""
								--"""+m_comp+"""
								GROUP BY ru.id,ru.login,monthly
								ORDER BY ru.login,monthly
								) SELECT * FROM qry
								"""
								cd= self.env.cr
								cd.execute(qry,(result_awal['date_trunc'],self._context['date_to']))
								resultx= cd.dictfetchall()
								for linex in resultx:
									select_date = """
									SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')::DATE
									"""
									cr= self.env.cr
									cr.execute(select_date,(linex['monthly'],))
									resulto= cr.fetchone()
									months = ''
									months=str(resulto[0].strftime('%Y-%m-%d'))
									targetz = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda d:d.analytic == False and d.name.id == values['user_id'] and str(d.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(d.date_to) <= months if not x.analytic_ac_id else d.analytic == True and tuple(d.analytic_ac_id.ids) == tuple([y.id for y in x.analytic_ac_id]) and d.name.id == values['user_id'] and str(d.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(d.date_to) <= months)
									if targetz:
										percents = (linex['tot_month'] / sum([x.target for x in targetz])) if sum([x.target for x in targetz])>0 else 0
									else:
										percents = 0
									vals = {
										'id': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id),
										'name': str(linex['monthly'].strftime('%B')),
										'level': 3,
										'trust': 'normal',
										'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
										{'name':self.format_value(sum([x.target for x in targetz]))},{'name':self.format_value(linex['tot_month'])},{'name':f"{percents:.1%}"}],
										# 'unfoldable': True,
										'parent_id': 'sales_%s_%s' % (values['user_id'],user_id)
									}
									lines.append(vals)
				# if lines:
				# 	for x in range(1):
				# 		vals = {
				# 			'id': 'New Customer',
				# 			'name': 'New Customer',
				# 			'level': 2,
				# 			'columns': [],
				# 		}
				# 		lines.append(vals)
									# if 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id):
									# 	select_date = """
									# 	SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')
									# 	"""
									# 	cr= self.env.cr
									# 	cr.execute(select_date,(linex['monthly'],))
									# 	resultz= cr.fetchone()
									# 	m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 	if linex['us_id'] == None:
									# 		m_partner = "AND so.user_id IS NULL"
									# 	qry = """
									# 	WITH qry AS(
									# 	SELECT
									# 	ru.id as us_id,
									# 	INITCAP(ru.login) AS login,
									# 	date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
									# 	sum(sol.price_total) AS tot_week
									# 	FROM sale_order so
									# 	LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 	LEFT JOIN res_company rc ON rc.id = so.company_id
									# 	LEFT JOIN res_users ru ON ru.id = so.user_id
									# 	LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 	WHERE so.state = 'done'
									# 	AND so.invoice_status = 'invoiced'
									# 	AND so.date_order::DATE BETWEEN %s AND %s
									# 	"""+m_partner+"""
									# 	"""+acc_idss+"""
									# 	--"""+m_comp+"""
									# 	GROUP BY ru.id,ru.login,weekly
									# 	ORDER BY ru.login,weekly
									# 	) SELECT * FROM qry
									# 	"""
									# 	cd= self.env.cr
									# 	cd.execute(qry,(linex['monthly'],resultz))
									# 	resulty= cd.dictfetchall()
									# 	i = 1
									# 	for liney in resulty:
									# 		vals = {
									# 			'id': 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id),
									# 			'name': 'Week %s'%(i),
									# 			'level': 6,
									# 			'columns': [{},{'name':self.format_value(liney['tot_week'])}],
									# 			'trust': 'normal',
									# 			'unfoldable': True,
									# 			'parent_id': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id)
									# 		}
									# 		i=i+1
									# 		lines.append(vals)
									# 		if 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id):
									# 			select_date = """
									# 			SELECT (date %s + interval '6 Day')
									# 			"""
									# 			cr= self.env.cr
									# 			cr.execute(select_date,(liney['weekly'],))
									# 			resultv= cr.fetchone()
				
									# 			select_date = """
									# 			SELECT date_part('month', %s)
									# 			"""
									# 			cs= self.env.cr
									# 			cs.execute(select_date,(linex['monthly'],))
									# 			resultzc= cs.fetchone()
				
									# 			m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 			if linex['us_id'] == None:
									# 				m_partner = "AND so.user_id IS NULL"
									# 			qry = """
									# 			WITH qry AS(
									# 			SELECT
									# 			ru.id as us_id,
									# 			INITCAP(ru.login) AS login,
									# 			date_trunc('day', so.date_order + interval '7 hour')  AS days ,
									# 			sum(sol.price_total) AS tot_day
									# 			FROM sale_order so
									# 			LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 			LEFT JOIN res_company rc ON rc.id = so.company_id
									# 			LEFT JOIN res_users ru ON ru.id = so.user_id
									# 			LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 			WHERE so.state = 'done'
									# 			AND so.invoice_status = 'invoiced'
									# 			AND so.date_order::DATE BETWEEN %s AND %s
									# 			"""+m_partner+"""
									# 			"""+acc_idss+"""
									# 			--"""+m_comp+"""
									# 			GROUP BY ru.id,ru.login,days
									# 			ORDER BY ru.login,days
									# 			) SELECT * FROM qry
									# 			WHERE days BETWEEN %s AND %s
									# 			AND date_part('month',days) = %s
									# 			"""
									# 			cd= self.env.cr
									# 			cd.execute(qry,(self._context['date_from'],self._context['date_to'],liney['weekly'],resultv,resultzc))
									# 			resultw= cd.dictfetchall()
									# 			for linez in resultw:
									# 				vals = {
									# 					'id': 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id),
									# 					'name': '\u2005\u2007'+str(linez['days'].strftime('%d-%m-%Y')),
									# 					'level': 6,
									# 					'columns': [{},{'name':self.format_value(linez['tot_day'])}],
									# 					'trust': 'normal',
									# 					'unfoldable': True,
									# 					'parent_id': 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id)
									# 				}
									# 				lines.append(vals)
									# 				if 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id):
									# 					m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 					if linex['us_id'] == None:
									# 						m_partner = "AND so.user_id IS NULL"
									# 					qri = """
									# 					WITH qry AS(
									# 					SELECT
									# 					so.id AS so_id,
									# 					so.name AS name_so,
									# 					sum(sol.price_total) AS total,
									# 					INITCAP(ru.login) AS login
									# 					FROM sale_order so
									# 					LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 					LEFT JOIN res_company rc ON rc.id = so.company_id
									# 					LEFT JOIN res_users ru ON ru.id = so.user_id
									# 					LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 					WHERE so.state = 'done'
									# 					AND so.invoice_status = 'invoiced'
									# 					AND so.date_order::DATE = %s
									# 					"""+m_partner+"""
									# 					"""+acc_idss+"""
									# 					--"""+m_comp+"""
									# 					GROUP BY so.id,ru.login
									# 					ORDER BY ru.login
									# 					) SELECT * FROM qry
									# 					"""
									# 					cm= self.env.cr
									# 					cm.execute(qri,(linez['days'],))
									# 					resultm= cm.dictfetchall()
									# 					for linej in resultm:
									# 						vals = {
									# 							'id': 'so_%s_%s_%s_%s_%s_%s' % (linej['so_id'],linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id),
									# 							'name': '\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+str(linej['name_so']),
									# 							'level': 6,
									# 							'columns': [{},{'name':self.format_value(linej['total'])}],
									# 							'trust': 'normal',
									# 							'parent_id': 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id)
									# 						}
									# 						lines.append(vals)
			else:
				if line_id and 'leader_' in line_id or line_id and 'sales_' in line_id or line_id and 'month_' in line_id or line_id and 'week' in line_id or line_id and 'day' in line_id or line_id and 'so_' in line_id:
					# print("YESSSSSSSSSSSSSSSSSSSSS ACCCC")
					partner_id_str = line_id.split('_')[2].replace('(','').replace(')','') if '(' in line_id else line_id.split('_')[1]
					# print("PARTNER",partner_id_str)
					# sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
					domain += [('user_id','=',int(line_id.split('_')[1])),('analytic_ac_id','in',tuple(map(int, partner_id_str.split(', '))))]
					# print("DOMAINNNN", domain)
					# if line_id and 'month_' in line_id:
					#     partner_id_str = line_id.split('_')[1]
					#     sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
				if len(tuple(self.env.context['allowed_company_ids']))>1:
					m_comp = "AND so.company_id in %s" % str(tuple(self.env.context['allowed_company_ids']))
				else:
					m_comp = "AND so.company_id = %s" % str(self.env.company.id)

				leader = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search(domain)
				member = [x.name for x in leader.members]
				awal_tahun = """SELECT date_trunc('year', date(%s))::DATE"""
				cr= self.env.cr
				cr.execute(awal_tahun,(self._context['date_from'],))
				result_awal= cr.dictfetchone()
				for x in leader:
					acc_idss = "AND sol.analytic_account_so in %s" % str(tuple([y.id for y in x.analytic_ac_id])) if x.analytic_ac_id else "--AND so.user_id"
					accs_ids = tuple([y.id for y in x.analytic_ac_id])
					target = 0
					user_id = x.user_id.id
					m_sale_person = "AND so.user_id in %s" % str(tuple([y.id for y in x.members])) if len([y.id for y in x.members])>1 else "AND so.user_id = %s" % str([y.id for y in x.members][0])
					querya = """SELECT
					ru.login AS cs_name,
					COALESCE(sum(sol.price_total),0) AS total_am,
					so.user_id AS user_id
					FROM sale_order so
					LEFT JOIN res_users ru ON ru.id = so.user_id
					LEFT JOIN sale_order_line sol ON sol.order_id = so.id
					-- WHERE so.company_id = 1
					WHERE so.state = 'done'
					AND so.invoice_status = 'invoiced'
					AND so.date_order::DATE BETWEEN %s AND %s
					"""+m_sale_person+"""
					"""+acc_idss+"""
					--"""+m_comp+"""
					GROUP BY ru.login,so.user_id
					ORDER BY cs_name"""
					cr= self.env.cr
					cr.execute(querya,(result_awal['date_trunc'],self._context['date_to']))
					# cr.execute(querya,(self._context['date_from'],self._context['date_to']))
					resulta= cr.dictfetchall()
					target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',tuple([y.id for y in x.analytic_ac_id]))]).filtered(lambda c:c.analytic == True and c.name.id in [y.id for y in x.members] and str(c.date_from) >= str(result_awal['date_trunc']) and  str(c.date_to) <= self._context['date_to'])
					if target:
						percent = (sum(x['total_am'] for x in resulta) / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
					else:
						percent = 0
					vals = {
						'id': 'leader_%s_%s' % (user_id,accs_ids),
						'name': x.name,
						'level': 2,
						'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
						{'name':self.format_value(sum([x.target for x in target]))},
						{'name':self.format_value(sum(x['total_am'] for x in resulta))},
						{'name':f"{percent:.1%}"}],
						'unfoldable': True,
						# 'unfolded': 'leader_%s' % (user_id,) in options.get('unfolded_lines'),
						'partner_id': user_id,
					}
					lines.append(vals)
					sales_person = "AND so.user_id in %s" % str(tuple([y.id for y in x.members])) if len([y.id for y in x.members])>1 else "AND so.user_id = %s" % str([y.id for y in x.members][0])
					if 'leader_%s_%s' % (user_id,accs_ids) in options.get('unfolded_lines'):
						# print("SALEEEEPERRRR", sales_person)
						query = """SELECT
						ru.login AS cs_name,
						sum(sol.price_total) AS total_am,
						so.user_id AS user_id,
						rp.name AS s_name
						FROM sale_order so
						LEFT JOIN res_users ru ON ru.id = so.user_id
						LEFT JOIN sale_order_line sol ON sol.order_id = so.id
						LEFT JOIN res_partner rp ON rp.id = ru.partner_id
						-- WHERE so.company_id = 1
						WHERE so.state = 'done'
						AND so.invoice_status = 'invoiced'
						AND so.date_order::DATE BETWEEN %s AND %s
						"""+sales_person+"""
						"""+acc_idss+"""
						--"""+m_comp+"""
						GROUP BY ru.login,rp.name,so.user_id
						ORDER BY cs_name"""
						cr= self.env.cr
						cr.execute(query,(result_awal['date_trunc'],self._context['date_to']))
						# cr.execute(query,(self._context['date_from'],self._context['date_to']))
						results= cr.dictfetchall()
				
						for values in results:
							target = 0
							# target = self.env['wu.sales.target'].search([('name','=',values['user_id']),('date_from','>=',self._context['date_from']),('date_to','<=',self._context['date_to'])])
							target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',tuple([y.id for y in x.analytic_ac_id]))]).filtered(lambda d:d.analytic == True and d.name.id == values['user_id'] and str(d.date_from) >= str(result_awal['date_trunc']) and  str(d.date_to) <= self._context['date_to'])
							if target:
								percent = (values['total_am'] / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
							else:
								percent = 0
							vals = {
								'id': 'sales_%s_%s_%s' % (values['user_id'],user_id,accs_ids),
								'name': '%s - %s'%(values['s_name'],str(result_awal['date_trunc'].strftime('%Y'))),
								'level': 2,
								'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
								{'name':self.format_value(sum([x.target for x in target]))},{'name':self.format_value(values['total_am'])},{'name':f"{percent:.1%}"}],
								'unfoldable': True,
								'trust': 'normal',
								# 'unfolded': 'sales_%s_%s' % (values['user_id'],user_id) in options.get('unfolded_lines'),
								'parent_id': 'leader_%s_%s' % (user_id,accs_ids)
							}
							lines.append(vals)
							if 'sales_%s_%s_%s' % (values['user_id'],user_id,accs_ids):
								m_partner = "AND so.user_id =%s" % str(values['user_id'])
								ms_partner = "AND name =%s" % str(values['user_id'])
								if values['user_id'] == None:
									m_partner = "AND so.user_id IS NULL"
									ms_partner = "AND name IS NULL"
								qry = """
								WITH qry AS(
								SELECT
								ru.id as us_id,
								INITCAP(ru.login) AS login,
								date_trunc('month', so.date_order + interval '7 hour')  AS monthly ,
								sum(sol.price_total) AS tot_month
								FROM sale_order so
								LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
								LEFT JOIN res_company rc ON rc.id = so.company_id
								LEFT JOIN res_users ru ON ru.id = so.user_id
								LEFT JOIN sale_order_line sol ON sol.order_id = so.id
								WHERE so.state = 'done'
								-- AND so.company_id = 1
								AND so.invoice_status = 'invoiced'
								AND so.date_order::DATE BETWEEN %s AND %s
								"""+m_partner+"""
								"""+acc_idss+"""
								--"""+m_comp+"""
								GROUP BY ru.id,ru.login,monthly
								ORDER BY ru.login,monthly
								) SELECT * FROM qry
								"""
								cd= self.env.cr
								# print("result_awal['date_trunc']",result_awal['date_trunc'])
								cd.execute(qry,(result_awal['date_trunc'],self._context['date_to']))
								resultx= cd.dictfetchall()
								for linex in resultx:
									select_date = """
									SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')::DATE
									"""
									cr= self.env.cr
									cr.execute(select_date,(linex['monthly'],))
									resulto= cr.fetchone()
									months = ''
									months=str(resulto[0].strftime('%Y-%m-%d'))
									# print('linex[monthly]',linex['monthly'])
									targetz = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',tuple([y.id for y in x.analytic_ac_id]))]).filtered(lambda d:d.analytic == True and d.name.id == values['user_id'] and str(d.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(d.date_to) <= months)
									if targetz:
										percents = (linex['tot_month'] / sum([x.target for x in targetz])) if sum([x.target for x in targetz])>0 else 0
									else:
										percents = 0
									vals = {
										'id': 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,accs_ids),
										'name': str(linex['monthly'].strftime('%B')),
										'level': 3,
										'trust': 'normal',
										'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
										{'name':self.format_value(sum([x.target for x in targetz]))},{'name':self.format_value(linex['tot_month'])},{'name':f"{percents:.1%}"}],
										# 'unfoldable': True,
										'parent_id': 'sales_%s_%s_%s' % (values['user_id'],user_id,accs_ids)
									}
									lines.append(vals)
									# if 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,accs_ids):
									# 	select_date = """
									# 	SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')
									# 	"""
									# 	cr= self.env.cr
									# 	cr.execute(select_date,(linex['monthly'],))
									# 	resultz= cr.fetchone()
									# 	print("RESULLLZZZZ", resultz)
									# 	m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 	if linex['us_id'] == None:
									# 		m_partner = "AND so.user_id IS NULL"
									# 	qry = """
									# 	WITH qry AS(
									# 	SELECT
									# 	ru.id as us_id,
									# 	INITCAP(ru.login) AS login,
									# 	date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
									# 	sum(sol.price_total) AS tot_week
									# 	FROM sale_order so
									# 	LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 	LEFT JOIN res_company rc ON rc.id = so.company_id
									# 	LEFT JOIN res_users ru ON ru.id = so.user_id
									# 	LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 	WHERE so.state = 'done'
									# 	AND so.invoice_status = 'invoiced'
									# 	AND so.date_order::DATE BETWEEN %s AND %s
									# 	"""+m_partner+"""
									# 	"""+acc_idss+"""
									# 	--"""+m_comp+"""
									# 	GROUP BY ru.id,ru.login,weekly
									# 	ORDER BY ru.login,weekly
									# 	) SELECT * FROM qry
									# 	"""
									# 	cd= self.env.cr
									# 	cd.execute(qry,(linex['monthly'],resultz))
									# 	resulty= cd.dictfetchall()
									# 	i = 1
									# 	for liney in resulty:
									# 		vals = {
									# 			'id': 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids),
									# 			'name': 'Week %s'%(i),
									# 			'level': 6,
									# 			'columns': [{},{'name':self.format_value(liney['tot_week'])}],
									# 			'trust': 'normal',
									# 			'unfoldable': True,
									# 			'parent_id': 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,accs_ids)
									# 		}
									# 		i=i+1
									# 		lines.append(vals)
									# 		if 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids):
									# 			select_date = """
									# 			SELECT (date %s + interval '6 Day')
									# 			"""
									# 			cr= self.env.cr
									# 			cr.execute(select_date,(liney['weekly'],))
									# 			resultv= cr.fetchone()
				
									# 			select_date = """
									# 			SELECT date_part('month', %s)
									# 			"""
									# 			cs= self.env.cr
									# 			cs.execute(select_date,(linex['monthly'],))
									# 			resultzc= cs.fetchone()
				
									# 			m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 			if linex['us_id'] == None:
									# 				m_partner = "AND so.user_id IS NULL"
									# 			qry = """
									# 			WITH qry AS(
									# 			SELECT
									# 			ru.id as us_id,
									# 			INITCAP(ru.login) AS login,
									# 			date_trunc('day', so.date_order + interval '7 hour')  AS days ,
									# 			sum(sol.price_total) AS tot_day
									# 			FROM sale_order so
									# 			LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 			LEFT JOIN res_company rc ON rc.id = so.company_id
									# 			LEFT JOIN res_users ru ON ru.id = so.user_id
									# 			LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 			WHERE so.state = 'done'
									# 			AND so.invoice_status = 'invoiced'
									# 			AND so.date_order::DATE BETWEEN %s AND %s
									# 			"""+m_partner+"""
									# 			"""+acc_idss+"""
									# 			--"""+m_comp+"""
									# 			GROUP BY ru.id,ru.login,days
									# 			ORDER BY ru.login,days
									# 			) SELECT * FROM qry
									# 			WHERE days BETWEEN %s AND %s
									# 			AND date_part('month',days) = %s
									# 			"""
									# 			cd= self.env.cr
									# 			cd.execute(qry,(result_awal['date_trunc'],self._context['date_to'],liney['weekly'],resultv,resultzc))
									# 			resultw= cd.dictfetchall()
									# 			for linez in resultw:
									# 				vals = {
									# 					'id': 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids),
									# 					'name': '\u2005\u2007'+str(linez['days'].strftime('%d-%m-%Y')),
									# 					'level': 6,
									# 					'columns': [{},{'name':self.format_value(linez['tot_day'])}],
									# 					'trust': 'normal',
									# 					'unfoldable': True,
									# 					'parent_id': 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids)
									# 				}
									# 				lines.append(vals)
									# 				if 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids):
									# 					m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									# 					if linex['us_id'] == None:
									# 						m_partner = "AND so.user_id IS NULL"
									# 					qri = """
									# 					WITH qry AS(
									# 					SELECT
									# 					so.id AS so_id,
									# 					so.name AS name_so,
									# 					sum(sol.price_total) AS total,
									# 					INITCAP(ru.login) AS login
									# 					FROM sale_order so
									# 					LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
									# 					LEFT JOIN res_company rc ON rc.id = so.company_id
									# 					LEFT JOIN res_users ru ON ru.id = so.user_id
									# 					LEFT JOIN sale_order_line sol ON sol.order_id = so.id
									# 					WHERE so.state = 'done'
									# 					AND so.invoice_status = 'invoiced'
									# 					AND so.date_order::DATE = %s
									# 					"""+m_partner+"""
									# 					"""+acc_idss+"""
									# 					--"""+m_comp+"""
									# 					GROUP BY so.id,ru.login
									# 					ORDER BY ru.login
									# 					) SELECT * FROM qry
									# 					"""
									# 					cm= self.env.cr
									# 					cm.execute(qri,(linez['days'],))
									# 					resultm= cm.dictfetchall()
									# 					for linej in resultm:
									# 						vals = {
									# 							'id': 'so_%s_%s_%s_%s_%s_%s_%s' % (linej['so_id'],linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids),
									# 							'name': '\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+str(linej['name_so']),
									# 							'level': 6,
									# 							'columns': [{},{'name':self.format_value(linej['total'])}],
									# 							'trust': 'normal',
									# 							'parent_id': 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids)
									# 						}
									# 						lines.append(vals)
			if not line_id:
				domain = [('active','=',True),('members','in',self.env.user.id)]
				leaders = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search(domain)
				sales_person = "WHERE sales_pertama in %s" % str(tuple([y.id for y in leaders.members])) if len([y.id for y in leaders.members])>1 else "AND sales_id = %s" % str([y.id for y in leaders.members][0])
				query_count_new = """
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 1
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id
				ORDER BY so.partner_id,so.date_order DESC
				
				)
				SELECT count(cs_id) FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				--AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				WHERE
				date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas
				"""
				cr= self.env.cr
				cr.execute(query_count_new,(self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to']))
				result_count_new= cr.fetchone()
				query_cs_new = """
				SELECT * FROM
				(
				SELECT *
				,
				(SELECT user_id AS sales_pertama
				FROM sale_order
				WHERE id IN
				(
				(SELECT min(id)
				FROM sale_order so
				WHERE
				so.invoice_status = 'invoiced'
				AND so.partner_id = cs_id
				AND so.state = 'done'
				AND so.company_id = 1
				AND so.date_order::DATE BETWEEN end_funct AND start_max
				)))
				FROM
				(
				WITH abc AS
				(
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name,INITCAP(rp.city) AS city,so.customer_state
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 1
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id,so.customer_state
				ORDER BY so.partner_id,so.date_order DESC				
				)
				SELECT * FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				OR tgl_create_cs = (SELECT(to_char(date(tgl_order_between), 'YYYY-MM')))
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT name FROM sale_order WHERE id =
				(SELECT max(id) FROM sale_order
				WHERE partner_id = cs_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order::DATE = tgl_order_between
				))
				END AS so_sebelumnya
				FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT to_char(min(date_order)::DATE, 'YYYY-MM') FROM sale_order
				WHERE partner_id = cs_id
-- 				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				)
				END AS tgl_create_cs
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				-- WHERE abc.sales_id
				WHERE
				date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas)AS datas)AS datas
				WHERE ket_customer = 'baru'
				)
				SELECT * FROM abc				
				)
				AS datas
				)AS datas
				"""+sales_person+"""
				"""
				cr= self.env.cr
				cr.execute(query_cs_new,(self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to']))
				result_cs_new= cr.dictfetchall()
				valsz = {
				'id': 'new_customer_wu',
				'name': 'New Customer (Wujud Unggul) [%s]'%(len([x['cs_id'] for x in result_cs_new])),
				'level': 2,
				'unfoldable': True,
				'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
				{'name':''},{'name':''},
				{'name':''}
				# {'name':"{:.2f}".format((len([x['cs_id'] for x in result_cs_new])/result_count_new[0])*100 if result_count_new[0]>0 else 0)+'%'}
				],
				}
				lines.append(valsz)
				if result_cs_new:
					for x in result_cs_new:
						valsx = {
						'id': 'cs_new_wu',
						'name': x['cs_name'],
						'level': 3,
						'columns': [{'name':x['name']},{'name':x['start_max']},{'name':x['so_sebelumnya']},{'name':x['tgl_order_between']},{'name':x['city']},{'name':x['customer_state']}],
						'unfoldable': False,
						'trust': 'normal',
						'parent_id': 'new_customer_wu'
						}
						lines.append(valsx)
				else:
					valsx = {
					'id': 'cs_new_wu',
					'name': '-',
					'level': 3,
					'columns': [],
					'unfoldable': False,
					'trust': 'normal',
					'parent_id': 'new_customer_wu'
					}
					lines.append(valsx)
				query_cs_old = """
				SELECT * FROM
				(
				SELECT *
				,
				(SELECT user_id AS sales_pertama
				FROM sale_order
				WHERE id IN
				(
				(SELECT min(id)
				FROM sale_order so
				WHERE
				so.invoice_status = 'invoiced'
				AND so.partner_id = cs_id
				AND so.state = 'done'
				AND so.company_id = 1
				AND so.date_order::DATE BETWEEN end_funct AND start_max
				)))
				FROM
				(
				WITH abc AS
				(
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name,INITCAP(rp.city) AS city,so.customer_state
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 1
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id,so.customer_state
				ORDER BY so.partner_id,so.date_order DESC				
				)
				SELECT * FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				OR tgl_create_cs = (SELECT(to_char(date(tgl_order_between), 'YYYY-MM')))
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT name FROM sale_order WHERE id =
				(SELECT max(id) FROM sale_order
				WHERE partner_id = cs_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order::DATE = tgl_order_between
				))
				END AS so_sebelumnya
				FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT to_char(min(date_order)::DATE, 'YYYY-MM') FROM sale_order
				WHERE partner_id = cs_id
-- 				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				)
				END AS tgl_create_cs
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 1
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				-- WHERE abc.sales_id
				WHERE
				date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas)AS datas)AS datas
				WHERE ket_customer = 'lama'
				)
				SELECT * FROM abc				
				)
				AS datas
				)AS datas
				"""+sales_person+"""
				"""
				cr= self.env.cr
				cr.execute(query_cs_old,(self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to']))
				result_cs_old= cr.dictfetchall()
				valsw = {
				'id': 'old_customer_wu',
				'name': 'Old Customer (Wujud Unggul) [%s]'%(len([x['cs_id'] for x in result_cs_old])),
				'level': 2,
				'unfoldable': True,
				'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
				{'name':''},{'name':''},
				{'name':''}
				# {'name':"{:.2f}".format((len([x['cs_id'] for x in result_cs_old])/result_count_new[0])*100 if result_count_new[0]>0 else 0)+'%'}
				],
				}
				lines.append(valsw)
				if result_cs_old:
					for x in result_cs_old:
						valsx = {
						'id': 'cs_old_wu',
						'name': x['cs_name'],
						'level': 3,
						'columns': [{'name':x['name']},{'name':x['start_max']},{'name':x['so_sebelumnya']},{'name':x['tgl_order_between']},{'name':x['city']},{'name':x['customer_state']}],
						'unfoldable': False,
						'trust': 'normal',
						'parent_id': 'old_customer_wu'
						}
						lines.append(valsx)
				else:
					valsx = {
					'id': 'cs_old_wu',
					'name': '-',
					'level': 3,
					'columns': [],
					'unfoldable': False,
					'trust': 'normal',
					'parent_id': 'old_customer_wu'
					}
					lines.append(valsx)
				query_count_new_sub = """
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 2
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id
				ORDER BY so.partner_id,so.date_order DESC
				
				)
				SELECT count(cs_id) FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				--AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				WHERE
				date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas
				"""
				cr= self.env.cr
				cr.execute(query_count_new_sub,(self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to']))
				result_count_new_sub= cr.fetchone()
				query_cs_sub_new = """
				SELECT * FROM
				(
				SELECT *
				,
				(SELECT user_id AS sales_pertama
				FROM sale_order
				WHERE id IN
				(
				(SELECT min(id)
				FROM sale_order so
				WHERE
				so.invoice_status = 'invoiced'
				AND so.partner_id = cs_id
				AND so.state = 'done'
				AND so.company_id = 2
				AND so.date_order::DATE BETWEEN end_funct AND start_max
				)))
				FROM
				(
				WITH abc AS
				(
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name,INITCAP(rp.city) AS city,so.customer_state
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 2
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id,so.customer_state
				ORDER BY so.partner_id,so.date_order DESC				
				)
				SELECT * FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				OR tgl_create_cs = (SELECT(to_char(date(tgl_order_between), 'YYYY-MM')))
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT name FROM sale_order WHERE id =
				(SELECT max(id) FROM sale_order
				WHERE partner_id = cs_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order::DATE = tgl_order_between
				))
				END AS so_sebelumnya
				FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT to_char(min(date_order)::DATE, 'YYYY-MM') FROM sale_order
				WHERE partner_id = cs_id
-- 				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				)
				END AS tgl_create_cs
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				-- WHERE abc.sales_id
				WHERE
				date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas)AS datas)AS datas
				WHERE ket_customer = 'baru'
				)
				SELECT * FROM abc				
				)
				AS datas
				)AS datas
				"""+sales_person+"""
				"""
				cr= self.env.cr
				cr.execute(query_cs_sub_new,(self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to']))
				result_cs_sub_new= cr.dictfetchall()
				valsh = {
				'id': 'new_customer_sub',
				'name': 'New Customer (Subagio) [%s]'%(len([x['cs_id'] for x in result_cs_sub_new])),
				'level': 2,
				'unfoldable': True,
				'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
				{'name':''},{'name':''},
				{'name':''}
				# {'name':"{:.2f}".format((len([x['cs_id'] for x in result_cs_sub_new])/result_count_new_sub[0])*100 if result_count_new_sub[0]>0 else 0)+'%'}
				],
				}
				lines.append(valsh)
				if result_cs_sub_new:
					for x in result_cs_sub_new:
						valsx = {
						'id': 'cs_new_sub',
						'name': x['cs_name'],
						'level': 3,
						'columns': [{'name':x['name']},{'name':x['start_max']},{'name':x['so_sebelumnya']},{'name':x['tgl_order_between']},{'name':x['city']},{'name':x['customer_state']}],
						'unfoldable': False,
						'trust': 'normal',
						'parent_id': 'new_customer_sub'
						}
						lines.append(valsx)
				else:
					valsx = {
					'id': 'cs_new_sub',
					'name': '-',
					'level': 3,
					'columns': [],
					'unfoldable': False,
					'trust': 'normal',
					'parent_id': 'new_customer_sub'
					}
					lines.append(valsx)
				query_cs_sub_old = """
				SELECT * FROM
				(
				SELECT *
				,
				(SELECT user_id AS sales_pertama
				FROM sale_order
				WHERE id IN
				(
				(SELECT min(id)
				FROM sale_order so
				WHERE
				so.invoice_status = 'invoiced'
				AND so.partner_id = cs_id
				AND so.state = 'done'
				AND so.company_id = 2
				AND so.date_order::DATE BETWEEN end_funct AND start_max
				)))
				FROM
				(
				WITH abc AS
				(
				with abc as (
				SELECT 
				DISTINCT ON (so.partner_id)
				so.date_order,so.name,ru.login,
				so.user_id AS sales_id,rp.id AS cs_id,rp.name AS cs_name,INITCAP(rp.city) AS city,so.customer_state
				FROM sale_order so
				LEFT JOIN res_partner rp ON rp.id = so.partner_id
				LEFT JOIN res_users ru ON ru.id = so.user_id
				WHERE
				so.invoice_status = 'invoiced'
				AND so.state = 'done'
				AND rp.active = 't'
				AND so.company_id = 2
				AND so.date_order::DATE BETWEEN (SELECT(SELECT date(%s) - interval '365 day')::DATE)
				AND (SELECT date(%s)::DATE)
				GROUP BY so.date_order,so.name,ru.login,rp.id,rp.name,so.partner_id,so.user_id,so.customer_state
				ORDER BY so.partner_id,so.date_order DESC				
				)
				SELECT * FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between <= (start_max - interval '365 day')::DATE
				OR tgl_order_between IS NULL
				OR tgl_create_cs = (SELECT(to_char(date(tgl_order_between), 'YYYY-MM')))
				THEN 'baru'
				ELSE 'lama'
				END AS ket_customer
				FROM
				(SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT name FROM sale_order WHERE id =
				(SELECT max(id) FROM sale_order
				WHERE partner_id = cs_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order::DATE = tgl_order_between
				))
				END AS so_sebelumnya
				FROM
				(
				SELECT *,
				CASE WHEN tgl_order_between IS NOT NULL
				THEN
				(SELECT to_char(min(date_order)::DATE, 'YYYY-MM') FROM sale_order
				WHERE partner_id = cs_id
-- 				AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				)
				END AS tgl_create_cs
				FROM
				(
				SELECT *,
				CASE WHEN end_funct IS NOT NULL
				THEN
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order < start_max
				)
				END AS tgl_order_between
				FROM
				(
				SELECT *,
				(SELECT
				CASE WHEN DATE_PART('year', start_max) >= DATE_PART('year', date(%s)::DATE)
				THEN  
				date_trunc('month', date((start_max - interval '365 day')::DATE))::DATE
				END AS end_funct
				)
				FROM(
				SELECT *,
				(SELECT max(date_order)::DATE FROM sale_order
				WHERE partner_id = cs_id
				-- AND user_id = sales_id
				AND invoice_status = 'invoiced'
				AND state = 'done'
				AND company_id = 2
				AND date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				)
				AS start_max
				FROM abc
				-- WHERE abc.sales_id
				WHERE
				date_order BETWEEN 
				(SELECT (date_trunc('month', date(%s)))::DATE)
				AND
				(SELECT (((date_trunc('month', date(%s)))::DATE + interval '1 month')
				- interval '1 day')::DATE)
				ORDER BY
				abc.cs_name)AS datas)AS datas) AS datas)AS datas)AS datas)AS datas
				WHERE ket_customer = 'lama'
				)
				SELECT * FROM abc				
				)
				AS datas
				)AS datas
				"""+sales_person+"""
				"""
				cr= self.env.cr
				cr.execute(query_cs_sub_old,(self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to'],self._context['date_to']))
				result_cs_sub_old= cr.dictfetchall()
				valsw = {
				'id': 'old_customer_sub',
				'name': 'Old Customer (Subagio) [%s]'%(len([x['cs_id'] for x in result_cs_sub_old])),
				'level': 2,
				'unfoldable': True,
				'columns': [{'name':''},{'name':''},{'name':''},{},{},{},
				{'name':''},{'name':''},
				{'name':''}
				# {'name':"{:.2f}".format((len([x['cs_id'] for x in result_cs_sub_old])/result_count_new_sub[0])*100 if result_count_new_sub[0]>0 else 0)+'%'}
				],
				}
				lines.append(valsw)
				if result_cs_sub_old:
					for x in result_cs_sub_old:
						valsx = {
						'id': 'cs_old_sub',
						'name': x['cs_name'],
						'level': 3,
						'columns': [{'name':x['name']},{'name':x['start_max']},{'name':x['so_sebelumnya']},{'name':x['tgl_order_between']},{'name':x['city']},{'name':x['customer_state']}],
						'unfoldable': False,
						'trust': 'normal',
						'parent_id': 'old_customer_sub'
						}
						lines.append(valsx)
				else:
					valsx = {
					'id': 'cs_old_sub',
					'name': '-',
					'level': 3,
					'columns': [],
					'unfoldable': False,
					'trust': 'normal',
					'parent_id': 'old_customer_sub'
					}
					lines.append(valsx)
			return lines										# t_day = sum([x['total'] for x in resultm])
		# if self.env.user.has_group('wu_wz_kpi.group_target_staffx'):
		# 	sales_person = "AND so.user_id = %s"%str(self.env.user.id)
		# 	lines = []
		# 	if line_id and 'sales_' in line_id or line_id and 'month_' in line_id or line_id and 'week' in line_id or line_id and 'day' in line_id or line_id and 'so_' in line_id:
		# 		partner_id_str = line_id.split('_')[1]
		# 		sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
		# 		# if line_id and 'month_' in line_id:
		# 		#     partner_id_str = line_id.split('_')[1]
		# 		#     sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
		# 	if len(tuple(self.env.context['allowed_company_ids']))>1:
		# 		m_comp = "AND so.company_id in %s" % str(tuple(self.env.context['allowed_company_ids']))
		# 	else:
		# 		m_comp = "AND so.company_id = %s" % str(self.env.company.id)
		# 	query = """SELECT
		# 	ru.login AS cs_name,
		# 	sum(sol.price_total) AS total_am,
		# 	so.user_id AS user_id,
		# 	rp.name AS s_name
		# 	FROM sale_order so
		# 	LEFT JOIN res_users ru ON ru.id = so.user_id
		# 	LEFT JOIN sale_order_line sol ON sol.order_id = so.id
		# 	LEFT JOIN res_partner rp ON rp.id = ru.partner_id
		# 	-- WHERE so.company_id = 1
		# 	WHERE so.state = 'done'
		# 	AND so.invoice_status = 'invoiced'
		# 	AND so.date_order::DATE BETWEEN %s AND %s
		# 	"""+sales_person+"""
		# 	--"""+m_comp+"""
		# 	GROUP BY ru.login,rp.name,so.user_id
		# 	ORDER BY cs_name"""
		# 	cr= self.env.cr
		# 	cr.execute(query,(self._context['date_from'],self._context['date_to']))
		# 	results= cr.dictfetchall()
		# 	for values in results:
		# 		target = 0
		# 		# target = self.env['wu.sales.target'].search([('name','=',values['user_id']),('date_from','>=',self._context['date_from']),('date_to','<=',self._context['date_to'])])
		# 		target = self.env['wu.sales.target'].search([]).filtered(lambda x:x.name.id == values['user_id'] and str(x.date_from) >= self._context['date_from'] and  str(x.date_to) <= self._context['date_to'])
		# 		if target:
		# 			percent = (values['total_am'] / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
		# 		else:
		# 			percent = 0
		# 		vals = {
		# 			'id': 'sales_%s' % (values['user_id'],),
		# 			'name': values['s_name'],
		# 			'level': 2,
		# 			'columns': [{'name':self.format_value(sum([x.target for x in target]))},{'name':self.format_value(values['total_am'])},{'name':f"{percent:.1%}"}],
		# 			'unfoldable': True,
		# 			'unfolded': 'sales_%s' % (values['user_id'],) in options.get('unfolded_lines'),
		# 			'partner_id': values['user_id'],
		# 		}
		# 		lines.append(vals)
		# 		if 'sales_%s' % (values['user_id'],) in options.get('unfolded_lines'):
		# 			m_partner = "AND so.user_id =%s" % str(values['user_id'])
		# 			ms_partner = "AND name =%s" % str(values['user_id'])
		# 			if values['user_id'] == None:
		# 				m_partner = "AND so.user_id IS NULL"
		# 				ms_partner = "AND name IS NULL"
		# 			qry = """
		# 			WITH qry AS(
		# 			SELECT
		# 			ru.id as us_id,
		# 			INITCAP(ru.login) AS login,
		# 			date_trunc('month', so.date_order + interval '7 hour')  AS monthly ,
		# 			sum(sol.price_total) AS tot_month
		# 			FROM sale_order so
		# 			LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
		# 			LEFT JOIN res_company rc ON rc.id = so.company_id
		# 			LEFT JOIN res_users ru ON ru.id = so.user_id
		# 			LEFT JOIN sale_order_line sol ON sol.order_id = so.id
		# 			WHERE so.state = 'done'
		# 			-- AND so.company_id = 1
		# 			AND so.invoice_status = 'invoiced'
		# 			AND so.date_order::DATE BETWEEN %s AND %s
		# 			"""+m_partner+"""
		# 			--"""+m_comp+"""
		# 			GROUP BY ru.id,ru.login,monthly
		# 			ORDER BY ru.login,monthly
		# 			) SELECT * FROM qry
		# 			"""
		# 			cd= self.env.cr
		# 			cd.execute(qry,(self._context['date_from'],self._context['date_to']))
		# 			resultx= cd.dictfetchall()
		# 			for linex in resultx:
		# 				select_date = """
		# 				SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')::DATE
		# 				"""
		# 				cr= self.env.cr
		# 				cr.execute(select_date,(linex['monthly'],))
		# 				resulto= cr.fetchone()
		# 				months = ''
		# 				months=str(resulto[0].strftime('%Y-%m-%d'))
		# 				target = """
		# 				SELECT sum(target) FROM wu_sales_target
		# 				WHERE 
		# 				%s >= date_from
		# 				AND %s <= date_to
		# 				"""+ms_partner+"""
		# 				"""
		# 				cs= self.env.cr
		# 				cs.execute(target,(str(linex['monthly'].strftime('%Y-%m-%d')),months))
		# 				resulti= cs.fetchone()[0] or 0
		# 				if resulti:
		# 					percents = (linex['tot_month'] / resulti)
		# 				else:
		# 					percents = 0
		# 				vals = {
		# 					'id': 'month_%s_%s' % (linex['monthly'],values['user_id']),
		# 					'name': str(linex['monthly'].strftime('%B %Y')),
		# 					'level': 3,
		# 					'trust': 'normal',
		# 					'columns': [{'name':self.format_value(resulti)},{'name':self.format_value(linex['tot_month'])},{'name':f"{percents:.1%}"}],
		# 					'unfoldable': True,
		# 					'unfolded': 'month_%s_%s' % (linex['monthly'],values['user_id']) in options.get('unfolded_lines'),
		# 					'parent_id': 'sales_%s' % (values['user_id'])
		# 				}
		# 				lines.append(vals)
		# 				if 'month_%s_%s' % (linex['monthly'],linex['us_id']):
		# 					select_date = """
		# 					SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')
		# 					"""
		# 					cr= self.env.cr
		# 					cr.execute(select_date,(linex['monthly'],))
		# 					resultz= cr.fetchone()
		# 					m_partner = "AND so.user_id =%s" % str(linex['us_id'])
		# 					if linex['us_id'] == None:
		# 						m_partner = "AND so.user_id IS NULL"
		# 					qry = """
		# 					WITH qry AS(
		# 					SELECT
		# 					ru.id as us_id,
		# 					INITCAP(ru.login) AS login,
		# 					date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
		# 					sum(sol.price_total) AS tot_week
		# 					FROM sale_order so
		# 					LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
		# 					LEFT JOIN res_company rc ON rc.id = so.company_id
		# 					LEFT JOIN res_users ru ON ru.id = so.user_id
		# 					LEFT JOIN sale_order_line sol ON sol.order_id = so.id
		# 					WHERE so.state = 'done'
		# 					-- AND so.company_id = 1
		# 					AND so.invoice_status = 'invoiced'
		# 					AND so.date_order::DATE BETWEEN %s AND %s
		# 					"""+m_partner+"""
		# 					--"""+m_comp+"""
		# 					GROUP BY ru.id,ru.login,weekly
		# 					ORDER BY ru.login,weekly
		# 					) SELECT * FROM qry
		# 					"""
		# 					cd= self.env.cr
		# 					cd.execute(qry,(linex['monthly'],resultz))
		# 					resulty= cd.dictfetchall()
		# 					i = 1
		# 					for liney in resulty:
		# 						# target = """
		# 						# SELECT sum(target) FROM wu_sales_target
		# 						# WHERE name = %s
		# 						# AND %s >= date_from
		# 						# AND %s <= date_to
		# 						# """
		# 						# cs= self.env.cr
		# 						# cs.execute(target,(str(values['user_id']),str(liney['weekly']),str(liney['weekly'])))
		# 						# resulti= cs.fetchone()[0] or 0
		# 						vals = {
		# 							'id': 'week_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id']),
		# 							'name': 'Week %s'%(i),
		# 							'level': 6,
		# 							'columns': [{},{'name':self.format_value(liney['tot_week'])}],
		# 							'trust': 'normal',
		# 							'unfoldable': True,
		# 							# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
		# 							'parent_id': 'month_%s_%s' % (linex['monthly'],linex['us_id'])
		# 						}
		# 						i=i+1
		# 						lines.append(vals)
		# 						if 'week_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id']):
		# 							select_date = """
		# 							SELECT (date %s + interval '6 Day')
		# 							"""
		# 							cr= self.env.cr
		# 							cr.execute(select_date,(liney['weekly'],))
		# 							resultv= cr.fetchone()
		# 							select_date = """
		# 							SELECT date_part('month', %s)
		# 							"""
		# 							cs= self.env.cr
		# 							cs.execute(select_date,(linex['monthly'],))
		# 							resultzc= cs.fetchone()
		# 							m_partner = "AND so.user_id =%s" % str(linex['us_id'])
		# 							if linex['us_id'] == None:
		# 								m_partner = "AND so.user_id IS NULL"
		# 							qry = """
		# 							WITH qry AS(
		# 							SELECT
		# 							ru.id as us_id,
		# 							INITCAP(ru.login) AS login,
		# 							date_trunc('day', so.date_order + interval '7 hour')  AS days ,
		# 							sum(sol.price_total) AS tot_day
		# 							FROM sale_order so
		# 							LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
		# 							LEFT JOIN res_company rc ON rc.id = so.company_id
		# 							LEFT JOIN res_users ru ON ru.id = so.user_id
		# 							LEFT JOIN sale_order_line sol ON sol.order_id = so.id
		# 							WHERE so.state = 'done'
		# 							-- AND so.company_id = 1
		# 							AND so.invoice_status = 'invoiced'
		# 							AND so.date_order::DATE BETWEEN %s AND %s
		# 							"""+m_partner+"""
		# 							--"""+m_comp+"""
		# 							GROUP BY ru.id,ru.login,days
		# 							ORDER BY ru.login,days
		# 							) SELECT * FROM qry
		# 							WHERE days BETWEEN %s AND %s
		# 							AND date_part('month',days) = %s
		# 							"""
		# 							cd= self.env.cr
		# 							cd.execute(qry,(self._context['date_from'],self._context['date_to'],liney['weekly'],resultv,resultzc))
		# 							resultw= cd.dictfetchall()
		# 							for linez in resultw:
		# 								vals = {
		# 									'id': 'day_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id']),
		# 									'name': '\u2005\u2007'+str(linez['days'].strftime('%d-%m-%Y')),
		# 									'level': 6,
		# 									'columns': [{},{'name':self.format_value(linez['tot_day'])}],
		# 									'trust': 'normal',
		# 									'unfoldable': True,
		# 									# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
		# 									'parent_id': 'week_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'])
		# 								}
		# 								lines.append(vals)
		# 								if 'day_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id']):
		# 									m_partner = "AND so.user_id =%s" % str(linex['us_id'])
		# 									if linex['us_id'] == None:
		# 										m_partner = "AND so.user_id IS NULL"
		# 									qri = """
		# 									WITH qry AS(
		# 									SELECT
		# 									so.id AS so_id,
		# 									so.name AS name_so,
		# 									sum(sol.price_total) AS total,
		# 									INITCAP(ru.login) AS login
		# 									FROM sale_order so
		# 									LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
		# 									LEFT JOIN res_company rc ON rc.id = so.company_id
		# 									LEFT JOIN res_users ru ON ru.id = so.user_id
		# 									LEFT JOIN sale_order_line sol ON sol.order_id = so.id
		# 									WHERE so.state = 'done'
		# 									AND so.invoice_status = 'invoiced'
		# 									-- AND so.company_id = 1
		# 									AND so.date_order::DATE = %s
		# 									"""+m_partner+"""
		# 									--"""+m_comp+"""
		# 									GROUP BY so.id,ru.login
		# 									ORDER BY ru.login
		# 									) SELECT * FROM qry
		# 									"""
		# 									cm= self.env.cr
		# 									cm.execute(qri,(linez['days'],))
		# 									resultm= cm.dictfetchall()
		# 									for linej in resultm:
		# 										# print("resulty",liney)
		# 										vals = {
		# 											'id': 'so_%s_%s_%s_%s_%s' % (linej['so_id'],linez['days'],liney['weekly'],linex['monthly'],linex['us_id']),
		# 											'name': '\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+str(linej['name_so']),
		# 											'level': 6,
		# 											'columns': [{},{'name':self.format_value(linej['total'])}],
		# 											'trust': 'normal',
		# 											# 'unfoldable': True,
		# 											# 'unfolded': ,
		# 											'parent_id': 'day_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'])
		# 										}
		# 										lines.append(vals)


# 		# 	return lines


# class inheritsteam(models.Model):
# 	_inherit = 'crm.team'

# 	members = fields.Many2many('res.users',string='Members')
# 	analytic = fields.Boolean(string='Use analytic')
# 	analytic_ac_id = fields.Many2many('account.analytic.account',string='Analytic account')