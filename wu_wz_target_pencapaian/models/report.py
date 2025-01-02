# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, api, fields, _
from odoo.tools.misc import format_date


class report_my_target_pencapaian(models.AbstractModel):
	_name = "target.pencapaian.custom"
	_description = "Aged Receivable Custom"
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
		AND so.date_order::DATE BETWEEN date(%s) - interval '7 hour'
		AND date(%s) + interval '17 hour'
		"""
		cd= self.env.cr
		cd.execute(selects,(starts,ends))
		rez= cd.fetchone()
		return self.transform_to_rupiah_format(rez[0])

	def _get_columns_name(self, options):
		columns = [
			{},
			{'name': _("Target"),'class': 'number','style': 'white-space:nowrap;'},
			{'name': _("Pencapaian"),'class': 'number','style': 'white-space:nowrap;'},
			{'name': _("%"),'class': 'number','style': 'white-space:nowrap;'}
			# {},{},{},{},{},{},{},{},{},{},{}
		]
		return columns

	def _get_templates(self):
		templates = super(report_my_target_pencapaian, self)._get_templates()
		templates['main_template'] = 'wu_wz_target_pencapaian.template_aged_receivable_custom'
		try:
			self.env['ir.ui.view'].get_view_id('wu_wz_target_pencapaian.template_aged_receivable_custom_line_report')
			templates['line_template'] = 'wu_wz_target_pencapaian.template_aged_receivable_custom_line_report'
		except ValueError:
			pass
		return templates

	@api.model
	def _get_lines(self, options, line_id=None):
		# ctx = self.env.context.copy()
		# n_ctx = self.env['ir.config_parameter'].search([('key','=','ctx'+self.env.user.name),('value','=','t')])
		# print("n_ctx 1", n_ctx)
		# print("ctx 1", ctx)
		# select_range = """
		# SELECT date_trunc('month', current_date)::DATE AS start_date,(date_trunc('month', current_date) +
		# interval '1 month - 1 day')::DATE AS end_date
		# """
		# cr= self.env.cr
		# cr.execute(select_range,())
		# resultdate= cr.dictfetchall()
		# s_date = [x['start_date'].strftime('%Y-%m-%d') for x in resultdate][0]
		# e_date = [x['end_date'].strftime('%Y-%m-%d') for x in resultdate][0]
		# if 'mode_month' in ctx and not n_ctx.id:
		# 	# print("MASIIIIIIII ADAADADA")
		# 	# print("options 1", options)
		# 	options.update(date={'mode': 'range', 'date_from': s_date, 'date_to': e_date})
		# 	ctx.update(date_from=s_date,date_to=e_date)
		# 	self.env['ir.config_parameter'].create({'key':'ctx'+self.env.user.name,'value':'t'})
		# print("ctx 2",ctx)
		# print("n_ctx 2",n_ctx)
		m_comp = None
		if self.env.user.has_group('wu_wz_target_pencapaian.group_target_direktur'):
			# 	sales_person = "AND so.user_id = %s"%str(self.env.user.id)
			# else:
			# 	sales_person = '--ABC'
			lines = []
			total_resulta = []
			total_target = []
			domain = [('active','=',True),('user_id','!=',False),('analytic','=',False)]
			ac_domain = [('active','=',True),('user_id','!=',False),('analytic','=',True)]
			if line_id and 'leader_' in line_id or line_id and 'sales_' in line_id or line_id and 'month_' in line_id or line_id and 'week' in line_id or line_id and 'day' in line_id or line_id and 'so_' in line_id:
				partner_id_str = line_id.split('_')[1]
				ac_id_str = line_id.split('_')[2].replace('(','').replace(')','') if '(' in line_id else line_id.split('_')[1]
				# sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
				domain += [('user_id','=',int(partner_id_str))]
				ac_domain += [('user_id','=',int(partner_id_str)),('analytic_ac_id','in',tuple(map(int, ac_id_str.split(', '))))]
				# print("DOMAINNNN", domain)
				# if line_id and 'month_' in line_id:
				#     partner_id_str = line_id.split('_')[1]
				#     sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
			if len(tuple(self.env.context['allowed_company_ids']))>1:
				m_comp = "AND so.company_id in %s" % str(tuple(self.env.context['allowed_company_ids']))
			else:
				m_comp = "AND so.company_id = %s" % str(self.env.company.id)
	
			leader = self.env['crm.team'].search(domain)
			member = [x.id for x in leader.members]
			for x in leader:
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
				--"""+m_comp+"""
				GROUP BY ru.login,so.user_id
				ORDER BY cs_name"""
				cr= self.env.cr
				cr.execute(querya,(self._context['date_from'],self._context['date_to']))
				resulta= cr.dictfetchall()
				total_resulta.append(sum(x['total_am'] for x in resulta))
				target = self.env['wu.sales.target'].search([]).filtered(lambda c:c.name.id in [y.id for y in x.members] and  str(c.date_from) >= self._context['date_from'] and  str(c.date_to) <= self._context['date_to'])
				total_target.append(sum([x.target for x in target]))
				if target:
					percent = (sum(x['total_am'] for x in resulta) / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
				else:
					percent = 0
				vals = {
					'id': 'leader_%s' % (user_id,),
					'name': x.name,
					'level': 2,
					'columns': [{'name':self.format_value(sum([x.target for x in target]))},
					{'name':self.format_value(sum(x['total_am'] for x in resulta))},
					{'name':f"{percent:.1%}"}
					],
					'unfoldable': True,
					# 'unfolded': 'leader_%s' % (user_id,) in options.get('unfolded_lines'),
					'partner_id': user_id,
				}
				lines.append(vals)
				sales_person = "AND so.user_id in %s" % str(tuple([y.id for y in x.members])) if len([y.id for y in x.members])>1 else "AND so.user_id = %s" % str([y.id for y in x.members][0])
				if 'leader_%s' % (user_id,) in options.get('unfolded_lines'):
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
					--"""+m_comp+"""
					GROUP BY ru.login,rp.name,so.user_id
					ORDER BY cs_name"""
					cr= self.env.cr
					cr.execute(query,(self._context['date_from'],self._context['date_to']))
					results= cr.dictfetchall()
			
					for values in results:
						target = 0
						# target = self.env['wu.sales.target'].search([('name','=',values['user_id']),('date_from','>=',self._context['date_from']),('date_to','<=',self._context['date_to'])])
						target = self.env['wu.sales.target'].search([]).filtered(lambda x:x.name.id == values['user_id'] and str(x.date_from) >= self._context['date_from'] and  str(x.date_to) <= self._context['date_to'])
						if target:
							percent = (values['total_am'] / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
						else:
							percent = 0
						vals = {
							'id': 'sales_%s_%s' % (values['user_id'],user_id),
							'name': values['s_name'],
							'level': 2,
							'columns': [{'name':self.format_value(sum([x.target for x in target]))},{'name':self.format_value(values['total_am'])},{'name':f"{percent:.1%}"}],
							'unfoldable': True,
							'trust': 'normal',
							# 'unfolded': 'sales_%s_%s' % (values['user_id'],user_id) in options.get('unfolded_lines'),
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
							-- AND so.company_id = 1
							AND so.invoice_status = 'invoiced'
							AND so.date_order::DATE BETWEEN %s AND %s
							"""+m_partner+"""
							--"""+m_comp+"""
							GROUP BY ru.id,ru.login,monthly
							ORDER BY ru.login,monthly
							) SELECT * FROM qry
							"""
							cd= self.env.cr
							cd.execute(qry,(self._context['date_from'],self._context['date_to']))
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
								target = """
								SELECT sum(target) FROM wu_sales_target
								WHERE 
								%s >= date_from
								AND %s <= date_to
								"""+ms_partner+"""
								"""
								cs= self.env.cr
								cs.execute(target,(str(linex['monthly'].strftime('%Y-%m-%d')),months))
								resulti= cs.fetchone()[0] or 0
								if resulti:
									percents = (linex['tot_month'] / resulti)
								else:
									percents = 0
								vals = {
									'id': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id),
									'name': str(linex['monthly'].strftime('%B %Y')),
									'level': 3,
									'trust': 'normal',
									'columns': [{'name':self.format_value(resulti)},{'name':self.format_value(linex['tot_month'])},{'name':f"{percents:.1%}"}],
									'unfoldable': True,
									# 'unfolded': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id) in options.get('unfolded_lines'),
									'parent_id': 'sales_%s_%s' % (values['user_id'],user_id)
								}
								lines.append(vals)
								if 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id):
									select_date = """
									SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')
									"""
									cr= self.env.cr
									cr.execute(select_date,(linex['monthly'],))
									resultz= cr.fetchone()
									m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									if linex['us_id'] == None:
										m_partner = "AND so.user_id IS NULL"
									qry = """
									WITH qry AS(
									SELECT
									ru.id as us_id,
									INITCAP(ru.login) AS login,
									date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
									sum(sol.price_total) AS tot_week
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
									--"""+m_comp+"""
									GROUP BY ru.id,ru.login,weekly
									ORDER BY ru.login,weekly
									) SELECT * FROM qry
									"""
									cd= self.env.cr
									cd.execute(qry,(linex['monthly'],resultz))
									resulty= cd.dictfetchall()
									i = 1
									for liney in resulty:
										# target = """
										# SELECT sum(target) FROM wu_sales_target
										# WHERE name = %s
										# AND %s >= date_from
										# AND %s <= date_to
										# """
										# cs= self.env.cr
										# cs.execute(target,(str(values['user_id']),str(liney['weekly']),str(liney['weekly'])))
										# resulti= cs.fetchone()[0] or 0
										vals = {
											'id': 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id),
											'name': 'Week %s'%(i),
											'level': 6,
											'columns': [{},{'name':self.format_value(liney['tot_week'])}],
											'trust': 'normal',
											'unfoldable': True,
											# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
											'parent_id': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id)
										}
										i=i+1
										lines.append(vals)
										if 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id):
											select_date = """
											SELECT (date %s + interval '6 Day')
											"""
											cr= self.env.cr
											cr.execute(select_date,(liney['weekly'],))
											resultv= cr.fetchone()
			
											select_date = """
											SELECT date_part('month', %s)
											"""
											cs= self.env.cr
											cs.execute(select_date,(linex['monthly'],))
											resultzc= cs.fetchone()
			
											m_partner = "AND so.user_id =%s" % str(linex['us_id'])
											if linex['us_id'] == None:
												m_partner = "AND so.user_id IS NULL"
											qry = """
											WITH qry AS(
											SELECT
											ru.id as us_id,
											INITCAP(ru.login) AS login,
											date_trunc('day', so.date_order + interval '7 hour')  AS days ,
											sum(sol.price_total) AS tot_day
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
											--"""+m_comp+"""
											GROUP BY ru.id,ru.login,days
											ORDER BY ru.login,days
											) SELECT * FROM qry
											WHERE days BETWEEN %s AND %s
											AND date_part('month',days) = %s
											"""
											cd= self.env.cr
											cd.execute(qry,(self._context['date_from'],self._context['date_to'],liney['weekly'],resultv,resultzc))
											resultw= cd.dictfetchall()
											for linez in resultw:
												vals = {
													'id': 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id),
													'name': '\u2005\u2007'+str(linez['days'].strftime('%d-%m-%Y')),
													'level': 6,
													'columns': [{},{'name':self.format_value(linez['tot_day'])}],
													'trust': 'normal',
													'unfoldable': True,
													# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
													'parent_id': 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id)
												}
												lines.append(vals)
												if 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id):
													m_partner = "AND so.user_id =%s" % str(linex['us_id'])
													if linex['us_id'] == None:
														m_partner = "AND so.user_id IS NULL"
													qri = """
													WITH qry AS(
													SELECT
													so.id AS so_id,
													so.name AS name_so,
													sum(sol.price_total) AS total,
													INITCAP(ru.login) AS login
													FROM sale_order so
													LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
													LEFT JOIN res_company rc ON rc.id = so.company_id
													LEFT JOIN res_users ru ON ru.id = so.user_id
													LEFT JOIN sale_order_line sol ON sol.order_id = so.id
													WHERE so.state = 'done'
													AND so.invoice_status = 'invoiced'
													-- AND so.company_id = 1
													AND so.date_order::DATE = %s
													"""+m_partner+"""
													--"""+m_comp+"""
													GROUP BY so.id,ru.login
													ORDER BY ru.login
													) SELECT * FROM qry
													"""
													cm= self.env.cr
													cm.execute(qri,(linez['days'],))
													resultm= cm.dictfetchall()
													for linej in resultm:
														# print("resulty",liney)
														vals = {
															'id': 'so_%s_%s_%s_%s_%s_%s' % (linej['so_id'],linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id),
															'name': '\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+str(linej['name_so']),
															'level': 6,
															'columns': [{},{'name':self.format_value(linej['total'])}],
															'trust': 'normal',
															# 'unfoldable': True,
															# 'unfolded': ,
															'parent_id': 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id)
														}
														lines.append(vals)
			if ac_domain:
				leader = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search(ac_domain)
				# member = [x.name for x in leader.members]
				for x in leader:
					aac_ids = tuple([y.id for y in x.analytic_ac_id])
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
					AND sol.analytic_account_so in %s
					"""+m_sale_person+"""
					--"""+m_comp+"""
					GROUP BY ru.login,so.user_id
					ORDER BY cs_name"""
					cr= self.env.cr
					cr.execute(querya,(self._context['date_from'],self._context['date_to'],aac_ids))
					resulta= cr.dictfetchall()
					total_resulta.append(sum(x['total_am'] for x in resulta))
					target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',aac_ids)]).filtered(lambda c:c.analytic == True and c.name.id in [y.id for y in x.members] and  str(c.date_from) >= self._context['date_from'] and  str(c.date_to) <= self._context['date_to'])
					total_target.append(sum([x.target for x in target]))
					if target:
						percent = (sum(x['total_am'] for x in resulta) / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
					else:
						percent = 0
					vals = {
						'id': 'leader_%s_%s' % (user_id,aac_ids),
						'name': x.name,
						'level': 2,
						'columns': [{'name':self.format_value(sum([x.target for x in target]))},
						{'name':self.format_value(sum(x['total_am'] for x in resulta))},
						{'name':f"{percent:.1%}"}
						],
						'unfoldable': True,
						# 'unfolded': 'leader_%s' % (user_id,) in options.get('unfolded_lines'),
						'partner_id': user_id,
					}
					lines.append(vals)
					ac_sales_person = "AND so.user_id in %s" % str(tuple([y.id for y in x.members])) if len([y.id for y in x.members])>1 else "AND so.user_id = %s" % str([y.id for y in x.members][0])
					if 'leader_%s_%s' % (user_id,aac_ids) in options.get('unfolded_lines'):
						# print("SALEEEEPERRRR", ac_sales_person)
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
						AND sol.analytic_account_so in %s
						"""+ac_sales_person+"""
						--"""+m_comp+"""
						GROUP BY ru.login,rp.name,so.user_id
						ORDER BY cs_name"""
						cr= self.env.cr
						cr.execute(query,(self._context['date_from'],self._context['date_to'],aac_ids))
						results= cr.dictfetchall()
			
						for values in results:
							target = 0
							# target = self.env['wu.sales.target'].search([('name','=',values['user_id']),('date_from','>=',self._context['date_from']),('date_to','<=',self._context['date_to'])])
							target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',aac_ids)]).filtered(lambda x:x.analytic == True and x.name.id == values['user_id'] and str(x.date_from) >= self._context['date_from'] and  str(x.date_to) <= self._context['date_to'])
							if target:
								percent = (values['total_am'] / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
							else:
								percent = 0
							vals = {
								'id': 'sales_%s_%s_%s' % (values['user_id'],user_id,aac_ids),
								'name': values['s_name'],
								'level': 2,
								'columns': [{'name':self.format_value(sum([x.target for x in target]))},{'name':self.format_value(values['total_am'])},{'name':f"{percent:.1%}"}],
								'unfoldable': True,
								'trust': 'normal',
								# 'unfolded': 'sales_%s_%s' % (values['user_id'],user_id) in options.get('unfolded_lines'),
								'parent_id': 'leader_%s_%s' % (user_id,aac_ids)
							}
							lines.append(vals)
							if 'sales_%s_%s_%s' % (values['user_id'],user_id,aac_ids):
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
								AND sol.analytic_account_so in %s
								"""+m_partner+"""
								--"""+m_comp+"""
								GROUP BY ru.id,ru.login,monthly
								ORDER BY ru.login,monthly
								) SELECT * FROM qry
								"""
								cd= self.env.cr
								cd.execute(qry,(self._context['date_from'],self._context['date_to'],aac_ids))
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
									target = """
									SELECT sum(target) FROM wu_sales_target
									WHERE 
									%s >= date_from
									AND %s <= date_to
									"""+ms_partner+"""
									"""
									cs= self.env.cr
									cs.execute(target,(str(linex['monthly'].strftime('%Y-%m-%d')),months))
									resulti= cs.fetchone()[0] or 0
									targetx = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',aac_ids)]).filtered(lambda x:x.analytic == True and x.name.id == values['user_id'] and str(x.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(x.date_to) <= months)
									if targetx:
										percents = (linex['tot_month'] / sum([x.target for x in targetx])) if sum([x.target for x in targetx])>0 else 0
									else:
										percents = 0
									vals = {
										'id': 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,aac_ids),
										'name': str(linex['monthly'].strftime('%B %Y')),
										'level': 3,
										'trust': 'normal',
										'columns': [{'name':self.format_value(sum([x.target for x in targetx]))},{'name':self.format_value(linex['tot_month'])},{'name':f"{percents:.1%}"}],
										'unfoldable': True,
										# 'unfolded': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id) in options.get('unfolded_lines'),
										'parent_id': 'sales_%s_%s_%s' % (values['user_id'],user_id,aac_ids)
									}
									lines.append(vals)
									if 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,aac_ids):
										select_date = """
										SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')
										"""
										cr= self.env.cr
										cr.execute(select_date,(linex['monthly'],))
										resultz= cr.fetchone()
										m_partner = "AND so.user_id =%s" % str(linex['us_id'])
										if linex['us_id'] == None:
											m_partner = "AND so.user_id IS NULL"
										qry = """
										WITH qry AS(
										SELECT
										ru.id as us_id,
										INITCAP(ru.login) AS login,
										date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
										sum(sol.price_total) AS tot_week
										FROM sale_order so
										LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
										LEFT JOIN res_company rc ON rc.id = so.company_id
										LEFT JOIN res_users ru ON ru.id = so.user_id
										LEFT JOIN sale_order_line sol ON sol.order_id = so.id
										WHERE so.state = 'done'
										-- AND so.company_id = 1
										AND so.invoice_status = 'invoiced'
										AND so.date_order::DATE BETWEEN %s AND %s
										AND sol.analytic_account_so in %s
										"""+m_partner+"""
										--"""+m_comp+"""
										GROUP BY ru.id,ru.login,weekly
										ORDER BY ru.login,weekly
										) SELECT * FROM qry
										"""
										cd= self.env.cr
										cd.execute(qry,(linex['monthly'],resultz,aac_ids))
										resulty= cd.dictfetchall()
										i = 1
										for liney in resulty:
											# target = """
											# SELECT sum(target) FROM wu_sales_target
											# WHERE name = %s
											# AND %s >= date_from
											# AND %s <= date_to
											# """
											# cs= self.env.cr
											# cs.execute(target,(str(values['user_id']),str(liney['weekly']),str(liney['weekly'])))
											# resulti= cs.fetchone()[0] or 0
											vals = {
												'id': 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,aac_ids),
												'name': 'Week %s'%(i),
												'level': 6,
												'columns': [{},{'name':self.format_value(liney['tot_week'])}],
												'trust': 'normal',
												'unfoldable': True,
												# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
												'parent_id': 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,aac_ids)
											}
											i=i+1
											lines.append(vals)
											if 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,aac_ids):
												select_date = """
												SELECT (date %s + interval '6 Day')
												"""
												cr= self.env.cr
												cr.execute(select_date,(liney['weekly'],))
												resultv= cr.fetchone()			
												select_date = """
												SELECT date_part('month', %s)
												"""
												cs= self.env.cr
												cs.execute(select_date,(linex['monthly'],))
												resultzc= cs.fetchone()			
												m_partner = "AND so.user_id =%s" % str(linex['us_id'])
												if linex['us_id'] == None:
													m_partner = "AND so.user_id IS NULL"
												qry = """
												WITH qry AS(
												SELECT
												ru.id as us_id,
												INITCAP(ru.login) AS login,
												date_trunc('day', so.date_order + interval '7 hour')  AS days ,
												sum(sol.price_total) AS tot_day
												FROM sale_order so
												LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
												LEFT JOIN res_company rc ON rc.id = so.company_id
												LEFT JOIN res_users ru ON ru.id = so.user_id
												LEFT JOIN sale_order_line sol ON sol.order_id = so.id
												WHERE so.state = 'done'
												-- AND so.company_id = 1
												AND so.invoice_status = 'invoiced'
												AND so.date_order::DATE BETWEEN %s AND %s
												AND sol.analytic_account_so in %s
												"""+m_partner+"""
												--"""+m_comp+"""
												GROUP BY ru.id,ru.login,days
												ORDER BY ru.login,days
												) SELECT * FROM qry
												WHERE days BETWEEN %s AND %s
												AND date_part('month',days) = %s
												"""
												cd= self.env.cr
												cd.execute(qry,(self._context['date_from'],self._context['date_to'],aac_ids,liney['weekly'],resultv,resultzc))
												resultw= cd.dictfetchall()
												for linez in resultw:
													vals = {
														'id': 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,aac_ids),
														'name': '\u2005\u2007'+str(linez['days'].strftime('%d-%m-%Y')),
														'level': 6,
														'columns': [{},{'name':self.format_value(linez['tot_day'])}],
														'trust': 'normal',
														'unfoldable': True,
														# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
														'parent_id': 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,aac_ids)
													}
													lines.append(vals)
													if 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,aac_ids):
														m_partner = "AND so.user_id =%s" % str(linex['us_id'])
														if linex['us_id'] == None:
															m_partner = "AND so.user_id IS NULL"
														qri = """
														WITH qry AS(
														SELECT
														so.id AS so_id,
														so.name AS name_so,
														sum(sol.price_total) AS total,
														INITCAP(ru.login) AS login
														FROM sale_order so
														LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
														LEFT JOIN res_company rc ON rc.id = so.company_id
														LEFT JOIN res_users ru ON ru.id = so.user_id
														LEFT JOIN sale_order_line sol ON sol.order_id = so.id
														WHERE so.state = 'done'
														AND so.invoice_status = 'invoiced'
														-- AND so.company_id = 1
														AND so.date_order::DATE = %s
														AND sol.analytic_account_so in %s
														"""+m_partner+"""
														--"""+m_comp+"""
														GROUP BY so.id,ru.login
														ORDER BY ru.login
														) SELECT * FROM qry
														"""
														cm= self.env.cr
														cm.execute(qri,(linez['days'],aac_ids))
														resultm= cm.dictfetchall()
														for linej in resultm:
															# print("resulty",liney)
															vals = {
																'id': 'so_%s_%s_%s_%s_%s_%s_%s' % (linej['so_id'],linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,aac_ids),
																'name': '\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+str(linej['name_so']),
																'level': 6,
																'columns': [{},{'name':self.format_value(linej['total'])}],
																'trust': 'normal',
																# 'unfoldable': True,
																# 'unfolded': ,
																'parent_id': 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,aac_ids)
															}
															lines.append(vals)
			percentage = 0
			if sum(total_resulta) != 0 and sum(total_target) != 0:
				percentage = sum(total_resulta) / sum(total_target)
			if not line_id:
				vals = {
				'id':'Total',
				'name':_('Total'),
				'level': 2,
				'columns':[
				{'name':self.format_value(sum(total_target))},
				{'name':self.format_value(sum(total_resulta))},
				{'name':f"{percentage:.1%}"}
				]
				}
				lines.append(vals)										# t_day = sum([x['total'] for x in resultm])
			return lines										# t_day = sum([x['total'] for x in resultm])
		if self.env.user.has_group('wu_wz_target_pencapaian.group_target_manager'):
			# print("INI MANGERRRRRRRRR")
			# 	sales_person = "AND so.user_id = %s"%str(self.env.user.id)
			# else:
			# 	sales_person = '--ABC'
			lines = []
			total_resulta = []
			total_target = []
			domain = [('active','=',True),('user_id','=',self.env.user.id)]
			leaders = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search(domain)
			if not [y.id for y in leaders.analytic_ac_id]:
				if line_id and 'leader_' in line_id or line_id and 'sales_' in line_id or line_id and 'month_' in line_id or line_id and 'week' in line_id or line_id and 'day' in line_id or line_id and 'so_' in line_id:
					partner_id_str = line_id.split('_')[1]
					# print("PARTNER",partner_id_str)
					# sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
					domain += [('user_id','=',self.env.user.id)]
					# print("DOMAINNNN", domain)
					# if line_id and 'month_' in line_id:
					#     partner_id_str = line_id.split('_')[1]
					#     sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
				if len(tuple(self.env.context['allowed_company_ids']))>1:
					m_comp = "AND so.company_id in %s" % str(tuple(self.env.context['allowed_company_ids']))
				else:
					m_comp = "AND so.company_id = %s" % str(self.env.company.id)
		
				# print("MMMMMMMDOMAINNN", domain)
				leader = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search(domain)
				member = [x.name for x in leader.members]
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
					cr.execute(querya,(self._context['date_from'],self._context['date_to']))
					resulta= cr.dictfetchall()
					total_resulta.append(sum(x['total_am'] for x in resulta))
					target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda c:c.analytic == False and c.name.id in [y.id for y in x.members] and str(c.date_from) >= self._context['date_from'] and  str(c.date_to) <= self._context['date_to'] if not x.analytic_ac_id else c.analytic == True and tuple(c.analytic_ac_id.ids) == tuple([y.id for y in x.analytic_ac_id]) and c.name.id in [y.id for y in x.members] and str(c.date_from) >= self._context['date_from'] and  str(c.date_to) <= self._context['date_to'])
					total_target.append(sum([x.target for x in target]))
					if target:
						percent = (sum(x['total_am'] for x in resulta) / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
					else:
						percent = 0
					# print("NAME", [y.name for y in x.member_ids])
					vals = {
						'id': 'leader_%s' % (user_id,),
						'name': x.name,
						'level': 2,
						'columns': [{'name':self.format_value(sum([x.target for x in target]))},
						{'name':self.format_value(sum(x['total_am'] for x in resulta))},
						{'name':f"{percent:.1%}"}],
						'unfoldable': True,
						# 'unfolded': 'leader_%s' % (user_id,) in options.get('unfolded_lines'),
						'partner_id': user_id,
					}
					lines.append(vals)
					sales_person = "AND so.user_id in %s" % str(tuple([y.id for y in x.members])) if len([y.id for y in x.members])>1 else "AND so.user_id = %s" % str([y.id for y in x.members][0])
					if 'leader_%s' % (user_id,) in options.get('unfolded_lines'):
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
						cr.execute(query,(self._context['date_from'],self._context['date_to']))
						results= cr.dictfetchall()
				
						for values in results:
							target = 0
							# target = self.env['wu.sales.target'].search([('name','=',values['user_id']),('date_from','>=',self._context['date_from']),('date_to','<=',self._context['date_to'])])
							target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda d:d.analytic == False and d.name.id == values['user_id'] and str(d.date_from) >= self._context['date_from'] and  str(d.date_to) <= self._context['date_to'] if not x.analytic_ac_id else d.analytic == True and tuple(d.analytic_ac_id.ids) == tuple([y.id for y in x.analytic_ac_id]) and d.name.id == values['user_id'] and str(d.date_from) >= self._context['date_from'] and  str(d.date_to) <= self._context['date_to'])
							if target:
								percent = (values['total_am'] / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
							else:
								percent = 0
							vals = {
								'id': 'sales_%s_%s' % (values['user_id'],user_id),
								'name': values['s_name'],
								'level': 2,
								'columns': [{'name':self.format_value(sum([x.target for x in target]))},{'name':self.format_value(values['total_am'])},{'name':f"{percent:.1%}"}],
								'unfoldable': True,
								'trust': 'normal',
								# 'unfolded': 'sales_%s_%s' % (values['user_id'],user_id) in options.get('unfolded_lines'),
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
								cd.execute(qry,(self._context['date_from'],self._context['date_to']))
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
									# target = """
									# SELECT sum(target) FROM wu_sales_target
									# WHERE 
									# %s >= date_from
									# AND %s <= date_to
									# """+ms_partner+"""
									# """
									# cs= self.env.cr
									# cs.execute(target,(str(linex['monthly'].strftime('%Y-%m-%d')),months))
									# resulti= cs.fetchone()[0] or 0
									targetz = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda d:d.analytic == False and d.name.id == values['user_id'] and str(d.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(d.date_to) <= months if not x.analytic_ac_id else d.analytic == True and tuple(d.analytic_ac_id.ids) == tuple([y.id for y in x.analytic_ac_id]) and d.name.id == values['user_id'] and str(d.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(d.date_to) <= months)
									if targetz:
										percents = (linex['tot_month'] / sum([x.target for x in targetz])) if sum([x.target for x in targetz])>0 else 0
									else:
										percents = 0
									vals = {
										'id': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id),
										'name': str(linex['monthly'].strftime('%B %Y')),
										'level': 3,
										'trust': 'normal',
										'columns': [{'name':self.format_value(sum([x.target for x in targetz]))},{'name':self.format_value(linex['tot_month'])},{'name':f"{percents:.1%}"}],
										'unfoldable': True,
										# 'unfolded': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id) in options.get('unfolded_lines'),
										'parent_id': 'sales_%s_%s' % (values['user_id'],user_id)
									}
									lines.append(vals)
									if 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id):
										select_date = """
										SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')
										"""
										cr= self.env.cr
										cr.execute(select_date,(linex['monthly'],))
										resultz= cr.fetchone()
										m_partner = "AND so.user_id =%s" % str(linex['us_id'])
										if linex['us_id'] == None:
											m_partner = "AND so.user_id IS NULL"
										qry = """
										WITH qry AS(
										SELECT
										ru.id as us_id,
										INITCAP(ru.login) AS login,
										date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
										sum(sol.price_total) AS tot_week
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
										GROUP BY ru.id,ru.login,weekly
										ORDER BY ru.login,weekly
										) SELECT * FROM qry
										"""
										cd= self.env.cr
										cd.execute(qry,(linex['monthly'],resultz))
										resulty= cd.dictfetchall()
										i = 1
										for liney in resulty:
											# target = """
											# SELECT sum(target) FROM wu_sales_target
											# WHERE name = %s
											# AND %s >= date_from
											# AND %s <= date_to
											# """
											# cs= self.env.cr
											# cs.execute(target,(str(values['user_id']),str(liney['weekly']),str(liney['weekly'])))
											# resulti= cs.fetchone()[0] or 0
											vals = {
												'id': 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id),
												'name': 'Week %s'%(i),
												'level': 6,
												'columns': [{},{'name':self.format_value(liney['tot_week'])}],
												'trust': 'normal',
												'unfoldable': True,
												# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
												'parent_id': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id)
											}
											i=i+1
											lines.append(vals)
											if 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id):
												select_date = """
												SELECT (date %s + interval '6 Day')
												"""
												cr= self.env.cr
												cr.execute(select_date,(liney['weekly'],))
												resultv= cr.fetchone()
				
												select_date = """
												SELECT date_part('month', %s)
												"""
												cs= self.env.cr
												cs.execute(select_date,(linex['monthly'],))
												resultzc= cs.fetchone()
				
												m_partner = "AND so.user_id =%s" % str(linex['us_id'])
												if linex['us_id'] == None:
													m_partner = "AND so.user_id IS NULL"
												qry = """
												WITH qry AS(
												SELECT
												ru.id as us_id,
												INITCAP(ru.login) AS login,
												date_trunc('day', so.date_order + interval '7 hour')  AS days ,
												sum(sol.price_total) AS tot_day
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
												GROUP BY ru.id,ru.login,days
												ORDER BY ru.login,days
												) SELECT * FROM qry
												WHERE days BETWEEN %s AND %s
												AND date_part('month',days) = %s
												"""
												cd= self.env.cr
												cd.execute(qry,(self._context['date_from'],self._context['date_to'],liney['weekly'],resultv,resultzc))
												resultw= cd.dictfetchall()
												for linez in resultw:
													vals = {
														'id': 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id),
														'name': '\u2005\u2007'+str(linez['days'].strftime('%d-%m-%Y')),
														'level': 6,
														'columns': [{},{'name':self.format_value(linez['tot_day'])}],
														'trust': 'normal',
														'unfoldable': True,
														# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
														'parent_id': 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id)
													}
													lines.append(vals)
													if 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id):
														m_partner = "AND so.user_id =%s" % str(linex['us_id'])
														if linex['us_id'] == None:
															m_partner = "AND so.user_id IS NULL"
														qri = """
														WITH qry AS(
														SELECT
														so.id AS so_id,
														so.name AS name_so,
														sum(sol.price_total) AS total,
														INITCAP(ru.login) AS login
														FROM sale_order so
														LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
														LEFT JOIN res_company rc ON rc.id = so.company_id
														LEFT JOIN res_users ru ON ru.id = so.user_id
														LEFT JOIN sale_order_line sol ON sol.order_id = so.id
														WHERE so.state = 'done'
														AND so.invoice_status = 'invoiced'
														-- AND so.company_id = 1
														AND so.date_order::DATE = %s
														"""+m_partner+"""
														"""+acc_idss+"""
														--"""+m_comp+"""
														GROUP BY so.id,ru.login
														ORDER BY ru.login
														) SELECT * FROM qry
														"""
														cm= self.env.cr
														cm.execute(qri,(linez['days'],))
														resultm= cm.dictfetchall()
														for linej in resultm:
															# print("resulty",liney)
															vals = {
																'id': 'so_%s_%s_%s_%s_%s_%s' % (linej['so_id'],linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id),
																'name': '\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+str(linej['name_so']),
																'level': 6,
																'columns': [{},{'name':self.format_value(linej['total'])}],
																'trust': 'normal',
																# 'unfoldable': True,
																# 'unfolded': ,
																'parent_id': 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id)
															}
															lines.append(vals)
			else:
				if line_id and 'leader_' in line_id or line_id and 'sales_' in line_id or line_id and 'month_' in line_id or line_id and 'week' in line_id or line_id and 'day' in line_id or line_id and 'so_' in line_id:
					# print("YESSSSSSSSSSSSSSSSSSSSS ACCCC")
					partner_id_str = line_id.split('_')[2].replace('(','').replace(')','') if '(' in line_id else line_id.split('_')[1]
					# print("PARTNER",partner_id_str)
					# sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
					domain += [('user_id','=',self.env.user.id),('analytic_ac_id','in',tuple(map(int, partner_id_str.split(', '))))]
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
					cr.execute(querya,(self._context['date_from'],self._context['date_to']))
					resulta= cr.dictfetchall()
					total_resulta.append(sum(x['total_am'] for x in resulta))
					target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',tuple([y.id for y in x.analytic_ac_id]))]).filtered(lambda c:c.analytic == True and c.name.id in [y.id for y in x.members] and str(c.date_from) >= self._context['date_from'] and  str(c.date_to) <= self._context['date_to'])
					total_target.append(sum([x.target for x in target]))
					if target:
						percent = (sum(x['total_am'] for x in resulta) / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
					else:
						percent = 0
					# print("NAME", [y.name for y in x.member_ids])
					vals = {
						'id': 'leader_%s_%s' % (user_id,accs_ids),
						'name': x.name,
						'level': 2,
						'columns': [{'name':self.format_value(sum([x.target for x in target]))},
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
						cr.execute(query,(self._context['date_from'],self._context['date_to']))
						results= cr.dictfetchall()
				
						for values in results:
							target = 0
							# target = self.env['wu.sales.target'].search([('name','=',values['user_id']),('date_from','>=',self._context['date_from']),('date_to','<=',self._context['date_to'])])
							target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',tuple([y.id for y in x.analytic_ac_id]))]).filtered(lambda d:d.analytic == True and d.name.id == values['user_id'] and str(d.date_from) >= self._context['date_from'] and  str(d.date_to) <= self._context['date_to'])
							if target:
								percent = (values['total_am'] / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
							else:
								percent = 0
							vals = {
								'id': 'sales_%s_%s_%s' % (values['user_id'],user_id,accs_ids),
								'name': values['s_name'],
								'level': 2,
								'columns': [{'name':self.format_value(sum([x.target for x in target]))},{'name':self.format_value(values['total_am'])},{'name':f"{percent:.1%}"}],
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
								cd.execute(qry,(self._context['date_from'],self._context['date_to']))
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
									# target = """
									# SELECT sum(target) FROM wu_sales_target
									# WHERE 
									# %s >= date_from
									# AND %s <= date_to
									# """+ms_partner+"""
									# """
									# cs= self.env.cr
									# cs.execute(target,(str(linex['monthly'].strftime('%Y-%m-%d')),months))
									# resulti= cs.fetchone()[0] or 0
									targetz = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',tuple([y.id for y in x.analytic_ac_id]))]).filtered(lambda d:d.analytic == True and d.name.id == values['user_id'] and str(d.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(d.date_to) <= months)
									if targetz:
										percents = (linex['tot_month'] / sum([x.target for x in targetz])) if sum([x.target for x in targetz])>0 else 0
									else:
										percents = 0
									vals = {
										'id': 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,accs_ids),
										'name': str(linex['monthly'].strftime('%B %Y')),
										'level': 3,
										'trust': 'normal',
										'columns': [{'name':self.format_value(sum([x.target for x in targetz]))},{'name':self.format_value(linex['tot_month'])},{'name':f"{percents:.1%}"}],
										'unfoldable': True,
										# 'unfolded': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id) in options.get('unfolded_lines'),
										'parent_id': 'sales_%s_%s_%s' % (values['user_id'],user_id,accs_ids)
									}
									lines.append(vals)
									if 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,accs_ids):
										select_date = """
										SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')
										"""
										cr= self.env.cr
										cr.execute(select_date,(linex['monthly'],))
										resultz= cr.fetchone()
										m_partner = "AND so.user_id =%s" % str(linex['us_id'])
										if linex['us_id'] == None:
											m_partner = "AND so.user_id IS NULL"
										qry = """
										WITH qry AS(
										SELECT
										ru.id as us_id,
										INITCAP(ru.login) AS login,
										date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
										sum(sol.price_total) AS tot_week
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
										GROUP BY ru.id,ru.login,weekly
										ORDER BY ru.login,weekly
										) SELECT * FROM qry
										"""
										cd= self.env.cr
										cd.execute(qry,(linex['monthly'],resultz))
										resulty= cd.dictfetchall()
										i = 1
										for liney in resulty:
											# target = """
											# SELECT sum(target) FROM wu_sales_target
											# WHERE name = %s
											# AND %s >= date_from
											# AND %s <= date_to
											# """
											# cs= self.env.cr
											# cs.execute(target,(str(values['user_id']),str(liney['weekly']),str(liney['weekly'])))
											# resulti= cs.fetchone()[0] or 0
											vals = {
												'id': 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids),
												'name': 'Week %s'%(i),
												'level': 6,
												'columns': [{},{'name':self.format_value(liney['tot_week'])}],
												'trust': 'normal',
												'unfoldable': True,
												# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
												'parent_id': 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,accs_ids)
											}
											i=i+1
											lines.append(vals)
											if 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids):
												select_date = """
												SELECT (date %s + interval '6 Day')
												"""
												cr= self.env.cr
												cr.execute(select_date,(liney['weekly'],))
												resultv= cr.fetchone()
				
												select_date = """
												SELECT date_part('month', %s)
												"""
												cs= self.env.cr
												cs.execute(select_date,(linex['monthly'],))
												resultzc= cs.fetchone()
				
												m_partner = "AND so.user_id =%s" % str(linex['us_id'])
												if linex['us_id'] == None:
													m_partner = "AND so.user_id IS NULL"
												qry = """
												WITH qry AS(
												SELECT
												ru.id as us_id,
												INITCAP(ru.login) AS login,
												date_trunc('day', so.date_order + interval '7 hour')  AS days ,
												sum(sol.price_total) AS tot_day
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
												GROUP BY ru.id,ru.login,days
												ORDER BY ru.login,days
												) SELECT * FROM qry
												WHERE days BETWEEN %s AND %s
												AND date_part('month',days) = %s
												"""
												cd= self.env.cr
												cd.execute(qry,(self._context['date_from'],self._context['date_to'],liney['weekly'],resultv,resultzc))
												resultw= cd.dictfetchall()
												for linez in resultw:
													vals = {
														'id': 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids),
														'name': '\u2005\u2007'+str(linez['days'].strftime('%d-%m-%Y')),
														'level': 6,
														'columns': [{},{'name':self.format_value(linez['tot_day'])}],
														'trust': 'normal',
														'unfoldable': True,
														# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
														'parent_id': 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids)
													}
													lines.append(vals)
													if 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids):
														m_partner = "AND so.user_id =%s" % str(linex['us_id'])
														if linex['us_id'] == None:
															m_partner = "AND so.user_id IS NULL"
														qri = """
														WITH qry AS(
														SELECT
														so.id AS so_id,
														so.name AS name_so,
														sum(sol.price_total) AS total,
														INITCAP(ru.login) AS login
														FROM sale_order so
														LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
														LEFT JOIN res_company rc ON rc.id = so.company_id
														LEFT JOIN res_users ru ON ru.id = so.user_id
														LEFT JOIN sale_order_line sol ON sol.order_id = so.id
														WHERE so.state = 'done'
														AND so.invoice_status = 'invoiced'
														-- AND so.company_id = 1
														AND so.date_order::DATE = %s
														"""+m_partner+"""
														"""+acc_idss+"""
														--"""+m_comp+"""
														GROUP BY so.id,ru.login
														ORDER BY ru.login
														) SELECT * FROM qry
														"""
														cm= self.env.cr
														cm.execute(qri,(linez['days'],))
														resultm= cm.dictfetchall()
														for linej in resultm:
															# print("resulty",liney)
															vals = {
																'id': 'so_%s_%s_%s_%s_%s_%s_%s' % (linej['so_id'],linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids),
																'name': '\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+str(linej['name_so']),
																'level': 6,
																'columns': [{},{'name':self.format_value(linej['total'])}],
																'trust': 'normal',
																# 'unfoldable': True,
																# 'unfolded': ,
																'parent_id': 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids)
															}
															lines.append(vals)
			percentage = 0
			if sum(total_resulta) != 0 and sum(total_target) != 0:
				percentage = sum(total_resulta) / sum(total_target)
			if not line_id:
				vals = {
				'id':'Total',
				'name':_('Total'),
				'level': 2,
				'columns':[
				{'name':self.format_value(sum(total_target))},
				{'name':self.format_value(sum(total_resulta))},
				{'name':f"{percentage:.1%}"}
				]
				}
				lines.append(vals)
			return lines
		if self.env.user.has_group('wu_wz_target_pencapaian.group_target_staff'):
			# print("INI MANGERRRRRRRRR")
			# 	sales_person = "AND so.user_id = %s"%str(self.env.user.id)
			# else:
			# 	sales_person = '--ABC'
			lines = []
			total_resulta = []
			total_target = []
			domain = [('active','=',True),('members','in',self.env.user.id)]
			leaders = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search(domain)
			if not [y.id for y in leaders.analytic_ac_id]:
				if line_id and 'leader_' in line_id or line_id and 'sales_' in line_id or line_id and 'month_' in line_id or line_id and 'week' in line_id or line_id and 'day' in line_id or line_id and 'so_' in line_id:
					partner_id_str = line_id.split('_')[1]
					# print("PARTNER",partner_id_str)
					# sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
					domain += [('user_id','=',int(line_id.split('_')[1]))]
					# print("DOMAINNNN", domain)
					# if line_id and 'month_' in line_id:
					#     partner_id_str = line_id.split('_')[1]
					#     sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
				if len(tuple(self.env.context['allowed_company_ids']))>1:
					m_comp = "AND so.company_id in %s" % str(tuple(self.env.context['allowed_company_ids']))
				else:
					m_comp = "AND so.company_id = %s" % str(self.env.company.id)
		
				# print("MMMMMMMDOMAINNN", domain)
				leader = self.sudo().with_context(force_company=[1,2]).env['crm.team'].search(domain)
				member = [x.name for x in leader.members]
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
					cr.execute(querya,(self._context['date_from'],self._context['date_to']))
					resulta= cr.dictfetchall()
					total_resulta.append(sum(x['total_am'] for x in resulta))
					target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda c:c.analytic == False and c.name.id == self.env.user.id and str(c.date_from) >= self._context['date_from'] and  str(c.date_to) <= self._context['date_to'] if not x.analytic_ac_id else c.analytic == True and tuple(c.analytic_ac_id.ids) == tuple([y.id for y in x.analytic_ac_id]) and c.name.id in [y.id for y in x.members] and str(c.date_from) >= self._context['date_from'] and  str(c.date_to) <= self._context['date_to'])
					total_target.append(sum([x.target for x in target]))
					if target:
						percent = (sum(x['total_am'] for x in resulta) / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
					else:
						percent = 0
					# print("NAME", [y.name for y in x.member_ids])
					vals = {
						'id': 'leader_%s' % (user_id,),
						'name': x.name,
						'level': 2,
						'columns': [{'name':self.format_value(sum([x.target for x in target]))},
						{'name':self.format_value(sum(x['total_am'] for x in resulta))},
						{'name':f"{percent:.1%}"}],
						'unfoldable': True,
						# 'unfolded': 'leader_%s' % (user_id,) in options.get('unfolded_lines'),
						'partner_id': user_id,
					}
					lines.append(vals)
					sales_person = "AND so.user_id = %s" % str(self.env.user.id)
					if 'leader_%s' % (user_id,) in options.get('unfolded_lines'):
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
						cr.execute(query,(self._context['date_from'],self._context['date_to']))
						results= cr.dictfetchall()
				
						for values in results:
							target = 0
							# target = self.env['wu.sales.target'].search([('name','=',values['user_id']),('date_from','>=',self._context['date_from']),('date_to','<=',self._context['date_to'])])
							target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda d:d.analytic == False and d.name.id == values['user_id'] and str(d.date_from) >= self._context['date_from'] and  str(d.date_to) <= self._context['date_to'] if not x.analytic_ac_id else d.analytic == True and tuple(d.analytic_ac_id.ids) == tuple([y.id for y in x.analytic_ac_id]) and d.name.id == values['user_id'] and str(d.date_from) >= self._context['date_from'] and  str(d.date_to) <= self._context['date_to'])
							if target:
								percent = (values['total_am'] / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
							else:
								percent = 0
							vals = {
								'id': 'sales_%s_%s' % (values['user_id'],user_id),
								'name': values['s_name'],
								'level': 2,
								'columns': [{'name':self.format_value(sum([x.target for x in target]))},{'name':self.format_value(values['total_am'])},{'name':f"{percent:.1%}"}],
								'unfoldable': True,
								'trust': 'normal',
								# 'unfolded': 'sales_%s_%s' % (values['user_id'],user_id) in options.get('unfolded_lines'),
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
								cd.execute(qry,(self._context['date_from'],self._context['date_to']))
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
									# target = """
									# SELECT sum(target) FROM wu_sales_target
									# WHERE 
									# %s >= date_from
									# AND %s <= date_to
									# """+ms_partner+"""
									# """
									# cs= self.env.cr
									# cs.execute(target,(str(linex['monthly'].strftime('%Y-%m-%d')),months))
									# resulti= cs.fetchone()[0] or 0
									targetz = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([]).filtered(lambda d:d.analytic == False and d.name.id == values['user_id'] and str(d.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(d.date_to) <= months if not x.analytic_ac_id else d.analytic == True and tuple(d.analytic_ac_id.ids) == tuple([y.id for y in x.analytic_ac_id]) and d.name.id == values['user_id'] and str(d.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(d.date_to) <= months)
									if targetz:
										percents = (linex['tot_month'] / sum([x.target for x in targetz])) if sum([x.target for x in targetz])>0 else 0
									else:
										percents = 0
									vals = {
										'id': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id),
										'name': str(linex['monthly'].strftime('%B %Y')),
										'level': 3,
										'trust': 'normal',
										'columns': [{'name':self.format_value(sum([x.target for x in targetz]))},{'name':self.format_value(linex['tot_month'])},{'name':f"{percents:.1%}"}],
										'unfoldable': True,
										# 'unfolded': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id) in options.get('unfolded_lines'),
										'parent_id': 'sales_%s_%s' % (values['user_id'],user_id)
									}
									lines.append(vals)
									if 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id):
										select_date = """
										SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')
										"""
										cr= self.env.cr
										cr.execute(select_date,(linex['monthly'],))
										resultz= cr.fetchone()
										m_partner = "AND so.user_id =%s" % str(linex['us_id'])
										if linex['us_id'] == None:
											m_partner = "AND so.user_id IS NULL"
										qry = """
										WITH qry AS(
										SELECT
										ru.id as us_id,
										INITCAP(ru.login) AS login,
										date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
										sum(sol.price_total) AS tot_week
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
										GROUP BY ru.id,ru.login,weekly
										ORDER BY ru.login,weekly
										) SELECT * FROM qry
										"""
										cd= self.env.cr
										cd.execute(qry,(linex['monthly'],resultz))
										resulty= cd.dictfetchall()
										i = 1
										for liney in resulty:
											# target = """
											# SELECT sum(target) FROM wu_sales_target
											# WHERE name = %s
											# AND %s >= date_from
											# AND %s <= date_to
											# """
											# cs= self.env.cr
											# cs.execute(target,(str(values['user_id']),str(liney['weekly']),str(liney['weekly'])))
											# resulti= cs.fetchone()[0] or 0
											vals = {
												'id': 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id),
												'name': 'Week %s'%(i),
												'level': 6,
												'columns': [{},{'name':self.format_value(liney['tot_week'])}],
												'trust': 'normal',
												'unfoldable': True,
												# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
												'parent_id': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id)
											}
											i=i+1
											lines.append(vals)
											if 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id):
												select_date = """
												SELECT (date %s + interval '6 Day')
												"""
												cr= self.env.cr
												cr.execute(select_date,(liney['weekly'],))
												resultv= cr.fetchone()
				
												select_date = """
												SELECT date_part('month', %s)
												"""
												cs= self.env.cr
												cs.execute(select_date,(linex['monthly'],))
												resultzc= cs.fetchone()
				
												m_partner = "AND so.user_id =%s" % str(linex['us_id'])
												if linex['us_id'] == None:
													m_partner = "AND so.user_id IS NULL"
												qry = """
												WITH qry AS(
												SELECT
												ru.id as us_id,
												INITCAP(ru.login) AS login,
												date_trunc('day', so.date_order + interval '7 hour')  AS days ,
												sum(sol.price_total) AS tot_day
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
												GROUP BY ru.id,ru.login,days
												ORDER BY ru.login,days
												) SELECT * FROM qry
												WHERE days BETWEEN %s AND %s
												AND date_part('month',days) = %s
												"""
												cd= self.env.cr
												cd.execute(qry,(self._context['date_from'],self._context['date_to'],liney['weekly'],resultv,resultzc))
												resultw= cd.dictfetchall()
												for linez in resultw:
													vals = {
														'id': 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id),
														'name': '\u2005\u2007'+str(linez['days'].strftime('%d-%m-%Y')),
														'level': 6,
														'columns': [{},{'name':self.format_value(linez['tot_day'])}],
														'trust': 'normal',
														'unfoldable': True,
														# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
														'parent_id': 'week_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id)
													}
													lines.append(vals)
													if 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id):
														m_partner = "AND so.user_id =%s" % str(linex['us_id'])
														if linex['us_id'] == None:
															m_partner = "AND so.user_id IS NULL"
														qri = """
														WITH qry AS(
														SELECT
														so.id AS so_id,
														so.name AS name_so,
														sum(sol.price_total) AS total,
														INITCAP(ru.login) AS login
														FROM sale_order so
														LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
														LEFT JOIN res_company rc ON rc.id = so.company_id
														LEFT JOIN res_users ru ON ru.id = so.user_id
														LEFT JOIN sale_order_line sol ON sol.order_id = so.id
														WHERE so.state = 'done'
														AND so.invoice_status = 'invoiced'
														-- AND so.company_id = 1
														AND so.date_order::DATE = %s
														"""+m_partner+"""
														"""+acc_idss+"""
														--"""+m_comp+"""
														GROUP BY so.id,ru.login
														ORDER BY ru.login
														) SELECT * FROM qry
														"""
														cm= self.env.cr
														cm.execute(qri,(linez['days'],))
														resultm= cm.dictfetchall()
														for linej in resultm:
															# print("resulty",liney)
															vals = {
																'id': 'so_%s_%s_%s_%s_%s_%s' % (linej['so_id'],linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id),
																'name': '\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+str(linej['name_so']),
																'level': 6,
																'columns': [{},{'name':self.format_value(linej['total'])}],
																'trust': 'normal',
																# 'unfoldable': True,
																# 'unfolded': ,
																'parent_id': 'day_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id)
															}
															lines.append(vals)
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
					cr.execute(querya,(self._context['date_from'],self._context['date_to']))
					resulta= cr.dictfetchall()
					total_resulta.append(sum(x['total_am'] for x in resulta))
					target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',tuple([y.id for y in x.analytic_ac_id]))]).filtered(lambda c:c.analytic == True and c.name.id == self.env.user.id and str(c.date_from) >= self._context['date_from'] and  str(c.date_to) <= self._context['date_to'])
					total_target.append(sum([x.target for x in target]))
					if target:
						percent = (sum(x['total_am'] for x in resulta) / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
					else:
						percent = 0
					vals = {
						'id': 'leader_%s_%s' % (user_id,accs_ids),
						'name': x.name,
						'level': 2,
						'columns': [{'name':self.format_value(sum([x.target for x in target]))},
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
						cr.execute(query,(self._context['date_from'],self._context['date_to']))
						results= cr.dictfetchall()
				
						for values in results:
							target = 0
							# target = self.env['wu.sales.target'].search([('name','=',values['user_id']),('date_from','>=',self._context['date_from']),('date_to','<=',self._context['date_to'])])
							target = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',tuple([y.id for y in x.analytic_ac_id]))]).filtered(lambda d:d.analytic == True and d.name.id == values['user_id'] and str(d.date_from) >= self._context['date_from'] and  str(d.date_to) <= self._context['date_to'])
							if target:
								percent = (values['total_am'] / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
							else:
								percent = 0
							vals = {
								'id': 'sales_%s_%s_%s' % (values['user_id'],user_id,accs_ids),
								'name': values['s_name'],
								'level': 2,
								'columns': [{'name':self.format_value(sum([x.target for x in target]))},{'name':self.format_value(values['total_am'])},{'name':f"{percent:.1%}"}],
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
								cd.execute(qry,(self._context['date_from'],self._context['date_to']))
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
									# target = """
									# SELECT sum(target) FROM wu_sales_target
									# WHERE 
									# %s >= date_from
									# AND %s <= date_to
									# """+ms_partner+"""
									# """
									# cs= self.env.cr
									# cs.execute(target,(str(linex['monthly'].strftime('%Y-%m-%d')),months))
									# resulti= cs.fetchone()[0] or 0
									targetz = self.sudo().with_context(force_company=[1,2]).env['wu.sales.target'].search([('analytic_ac_id','=',tuple([y.id for y in x.analytic_ac_id]))]).filtered(lambda d:d.analytic == True and d.name.id == values['user_id'] and str(d.date_from) >= str(linex['monthly'].strftime('%Y-%m-%d')) and  str(d.date_to) <= months)
									if targetz:
										percents = (linex['tot_month'] / sum([x.target for x in targetz])) if sum([x.target for x in targetz])>0 else 0
									else:
										percents = 0
									vals = {
										'id': 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,accs_ids),
										'name': str(linex['monthly'].strftime('%B %Y')),
										'level': 3,
										'trust': 'normal',
										'columns': [{'name':self.format_value(sum([x.target for x in targetz]))},{'name':self.format_value(linex['tot_month'])},{'name':f"{percents:.1%}"}],
										'unfoldable': True,
										# 'unfolded': 'month_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id) in options.get('unfolded_lines'),
										'parent_id': 'sales_%s_%s_%s' % (values['user_id'],user_id,accs_ids)
									}
									lines.append(vals)
									if 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,accs_ids):
										select_date = """
										SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')
										"""
										cr= self.env.cr
										cr.execute(select_date,(linex['monthly'],))
										resultz= cr.fetchone()
										m_partner = "AND so.user_id =%s" % str(linex['us_id'])
										if linex['us_id'] == None:
											m_partner = "AND so.user_id IS NULL"
										qry = """
										WITH qry AS(
										SELECT
										ru.id as us_id,
										INITCAP(ru.login) AS login,
										date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
										sum(sol.price_total) AS tot_week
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
										GROUP BY ru.id,ru.login,weekly
										ORDER BY ru.login,weekly
										) SELECT * FROM qry
										"""
										cd= self.env.cr
										cd.execute(qry,(linex['monthly'],resultz))
										resulty= cd.dictfetchall()
										i = 1
										for liney in resulty:
											# target = """
											# SELECT sum(target) FROM wu_sales_target
											# WHERE name = %s
											# AND %s >= date_from
											# AND %s <= date_to
											# """
											# cs= self.env.cr
											# cs.execute(target,(str(values['user_id']),str(liney['weekly']),str(liney['weekly'])))
											# resulti= cs.fetchone()[0] or 0
											vals = {
												'id': 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids),
												'name': 'Week %s'%(i),
												'level': 6,
												'columns': [{},{'name':self.format_value(liney['tot_week'])}],
												'trust': 'normal',
												'unfoldable': True,
												# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
												'parent_id': 'month_%s_%s_%s_%s' % (linex['monthly'],values['user_id'],user_id,accs_ids)
											}
											i=i+1
											lines.append(vals)
											if 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids):
												select_date = """
												SELECT (date %s + interval '6 Day')
												"""
												cr= self.env.cr
												cr.execute(select_date,(liney['weekly'],))
												resultv= cr.fetchone()
				
												select_date = """
												SELECT date_part('month', %s)
												"""
												cs= self.env.cr
												cs.execute(select_date,(linex['monthly'],))
												resultzc= cs.fetchone()
				
												m_partner = "AND so.user_id =%s" % str(linex['us_id'])
												if linex['us_id'] == None:
													m_partner = "AND so.user_id IS NULL"
												qry = """
												WITH qry AS(
												SELECT
												ru.id as us_id,
												INITCAP(ru.login) AS login,
												date_trunc('day', so.date_order + interval '7 hour')  AS days ,
												sum(sol.price_total) AS tot_day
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
												GROUP BY ru.id,ru.login,days
												ORDER BY ru.login,days
												) SELECT * FROM qry
												WHERE days BETWEEN %s AND %s
												AND date_part('month',days) = %s
												"""
												cd= self.env.cr
												cd.execute(qry,(self._context['date_from'],self._context['date_to'],liney['weekly'],resultv,resultzc))
												resultw= cd.dictfetchall()
												for linez in resultw:
													vals = {
														'id': 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids),
														'name': '\u2005\u2007'+str(linez['days'].strftime('%d-%m-%Y')),
														'level': 6,
														'columns': [{},{'name':self.format_value(linez['tot_day'])}],
														'trust': 'normal',
														'unfoldable': True,
														# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
														'parent_id': 'week_%s_%s_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids)
													}
													lines.append(vals)
													if 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids):
														m_partner = "AND so.user_id =%s" % str(linex['us_id'])
														if linex['us_id'] == None:
															m_partner = "AND so.user_id IS NULL"
														qri = """
														WITH qry AS(
														SELECT
														so.id AS so_id,
														so.name AS name_so,
														sum(sol.price_total) AS total,
														INITCAP(ru.login) AS login
														FROM sale_order so
														LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
														LEFT JOIN res_company rc ON rc.id = so.company_id
														LEFT JOIN res_users ru ON ru.id = so.user_id
														LEFT JOIN sale_order_line sol ON sol.order_id = so.id
														WHERE so.state = 'done'
														AND so.invoice_status = 'invoiced'
														-- AND so.company_id = 1
														AND so.date_order::DATE = %s
														"""+m_partner+"""
														"""+acc_idss+"""
														--"""+m_comp+"""
														GROUP BY so.id,ru.login
														ORDER BY ru.login
														) SELECT * FROM qry
														"""
														cm= self.env.cr
														cm.execute(qri,(linez['days'],))
														resultm= cm.dictfetchall()
														for linej in resultm:
															# print("resulty",liney)
															vals = {
																'id': 'so_%s_%s_%s_%s_%s_%s_%s' % (linej['so_id'],linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids),
																'name': '\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+str(linej['name_so']),
																'level': 6,
																'columns': [{},{'name':self.format_value(linej['total'])}],
																'trust': 'normal',
																# 'unfoldable': True,
																# 'unfolded': ,
																'parent_id': 'day_%s_%s_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'],user_id,accs_ids)
															}
															lines.append(vals)
			percentage = 0
			if sum(total_resulta) != 0 and sum(total_target) != 0:
				percentage = sum(total_resulta) / sum(total_target)
			if not line_id:
				vals = {
				'id':'Total',
				'name':_('Total'),
				'level': 2,
				'columns':[
				{'name':self.format_value(sum(total_target))},
				{'name':self.format_value(sum(total_resulta))},
				{'name':f"{percentage:.1%}"}
				]
				}
				lines.append(vals)
			return lines										# t_day = sum([x['total'] for x in resultm])
		if self.env.user.has_group('wu_wz_target_pencapaian.group_target_staffx'):
			sales_person = "AND so.user_id = %s"%str(self.env.user.id)
			lines = []
			if line_id and 'sales_' in line_id or line_id and 'month_' in line_id or line_id and 'week' in line_id or line_id and 'day' in line_id or line_id and 'so_' in line_id:
				partner_id_str = line_id.split('_')[1]
				sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
				# if line_id and 'month_' in line_id:
				#     partner_id_str = line_id.split('_')[1]
				#     sales_person = "AND so.user_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND so.user_id IS NULL"
			if len(tuple(self.env.context['allowed_company_ids']))>1:
				m_comp = "AND so.company_id in %s" % str(tuple(self.env.context['allowed_company_ids']))
			else:
				m_comp = "AND so.company_id = %s" % str(self.env.company.id)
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
			--"""+m_comp+"""
			GROUP BY ru.login,rp.name,so.user_id
			ORDER BY cs_name"""
			cr= self.env.cr
			cr.execute(query,(self._context['date_from'],self._context['date_to']))
			results= cr.dictfetchall()
			for values in results:
				target = 0
				# target = self.env['wu.sales.target'].search([('name','=',values['user_id']),('date_from','>=',self._context['date_from']),('date_to','<=',self._context['date_to'])])
				target = self.env['wu.sales.target'].search([]).filtered(lambda x:x.name.id == values['user_id'] and str(x.date_from) >= self._context['date_from'] and  str(x.date_to) <= self._context['date_to'])
				if target:
					percent = (values['total_am'] / sum([x.target for x in target])) if sum([x.target for x in target])>0 else 0
				else:
					percent = 0
				vals = {
					'id': 'sales_%s' % (values['user_id'],),
					'name': values['s_name'],
					'level': 2,
					'columns': [{'name':self.format_value(sum([x.target for x in target]))},{'name':self.format_value(values['total_am'])},{'name':f"{percent:.1%}"}],
					'unfoldable': True,
					'unfolded': 'sales_%s' % (values['user_id'],) in options.get('unfolded_lines'),
					'partner_id': values['user_id'],
				}
				lines.append(vals)
				if 'sales_%s' % (values['user_id'],) in options.get('unfolded_lines'):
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
					--"""+m_comp+"""
					GROUP BY ru.id,ru.login,monthly
					ORDER BY ru.login,monthly
					) SELECT * FROM qry
					"""
					cd= self.env.cr
					cd.execute(qry,(self._context['date_from'],self._context['date_to']))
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
						target = """
						SELECT sum(target) FROM wu_sales_target
						WHERE 
						%s >= date_from
						AND %s <= date_to
						"""+ms_partner+"""
						"""
						cs= self.env.cr
						cs.execute(target,(str(linex['monthly'].strftime('%Y-%m-%d')),months))
						resulti= cs.fetchone()[0] or 0
						if resulti:
							percents = (linex['tot_month'] / resulti)
						else:
							percents = 0
						vals = {
							'id': 'month_%s_%s' % (linex['monthly'],values['user_id']),
							'name': str(linex['monthly'].strftime('%B %Y')),
							'level': 3,
							'trust': 'normal',
							'columns': [{'name':self.format_value(resulti)},{'name':self.format_value(linex['tot_month'])},{'name':f"{percents:.1%}"}],
							'unfoldable': True,
							'unfolded': 'month_%s_%s' % (linex['monthly'],values['user_id']) in options.get('unfolded_lines'),
							'parent_id': 'sales_%s' % (values['user_id'])
						}
						lines.append(vals)
						if 'month_%s_%s' % (linex['monthly'],linex['us_id']):
							select_date = """
							SELECT (date_trunc('month', date %s) + interval '1 month - 1 day')
							"""
							cr= self.env.cr
							cr.execute(select_date,(linex['monthly'],))
							resultz= cr.fetchone()
							m_partner = "AND so.user_id =%s" % str(linex['us_id'])
							if linex['us_id'] == None:
								m_partner = "AND so.user_id IS NULL"
							qry = """
							WITH qry AS(
							SELECT
							ru.id as us_id,
							INITCAP(ru.login) AS login,
							date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
							sum(sol.price_total) AS tot_week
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
							--"""+m_comp+"""
							GROUP BY ru.id,ru.login,weekly
							ORDER BY ru.login,weekly
							) SELECT * FROM qry
							"""
							cd= self.env.cr
							cd.execute(qry,(linex['monthly'],resultz))
							resulty= cd.dictfetchall()
							i = 1
							for liney in resulty:
								# target = """
								# SELECT sum(target) FROM wu_sales_target
								# WHERE name = %s
								# AND %s >= date_from
								# AND %s <= date_to
								# """
								# cs= self.env.cr
								# cs.execute(target,(str(values['user_id']),str(liney['weekly']),str(liney['weekly'])))
								# resulti= cs.fetchone()[0] or 0
								vals = {
									'id': 'week_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id']),
									'name': 'Week %s'%(i),
									'level': 6,
									'columns': [{},{'name':self.format_value(liney['tot_week'])}],
									'trust': 'normal',
									'unfoldable': True,
									# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
									'parent_id': 'month_%s_%s' % (linex['monthly'],linex['us_id'])
								}
								i=i+1
								lines.append(vals)
								if 'week_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id']):
									select_date = """
									SELECT (date %s + interval '6 Day')
									"""
									cr= self.env.cr
									cr.execute(select_date,(liney['weekly'],))
									resultv= cr.fetchone()
									select_date = """
									SELECT date_part('month', %s)
									"""
									cs= self.env.cr
									cs.execute(select_date,(linex['monthly'],))
									resultzc= cs.fetchone()
									m_partner = "AND so.user_id =%s" % str(linex['us_id'])
									if linex['us_id'] == None:
										m_partner = "AND so.user_id IS NULL"
									qry = """
									WITH qry AS(
									SELECT
									ru.id as us_id,
									INITCAP(ru.login) AS login,
									date_trunc('day', so.date_order + interval '7 hour')  AS days ,
									sum(sol.price_total) AS tot_day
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
									--"""+m_comp+"""
									GROUP BY ru.id,ru.login,days
									ORDER BY ru.login,days
									) SELECT * FROM qry
									WHERE days BETWEEN %s AND %s
									AND date_part('month',days) = %s
									"""
									cd= self.env.cr
									cd.execute(qry,(self._context['date_from'],self._context['date_to'],liney['weekly'],resultv,resultzc))
									resultw= cd.dictfetchall()
									for linez in resultw:
										vals = {
											'id': 'day_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id']),
											'name': '\u2005\u2007'+str(linez['days'].strftime('%d-%m-%Y')),
											'level': 6,
											'columns': [{},{'name':self.format_value(linez['tot_day'])}],
											'trust': 'normal',
											'unfoldable': True,
											# 'unfolded': 'month_%s' % (linex['monthly']) in options.get('unfolded_lines'),
											'parent_id': 'week_%s_%s_%s' % (liney['weekly'],linex['monthly'],linex['us_id'])
										}
										lines.append(vals)
										if 'day_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id']):
											m_partner = "AND so.user_id =%s" % str(linex['us_id'])
											if linex['us_id'] == None:
												m_partner = "AND so.user_id IS NULL"
											qri = """
											WITH qry AS(
											SELECT
											so.id AS so_id,
											so.name AS name_so,
											sum(sol.price_total) AS total,
											INITCAP(ru.login) AS login
											FROM sale_order so
											LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
											LEFT JOIN res_company rc ON rc.id = so.company_id
											LEFT JOIN res_users ru ON ru.id = so.user_id
											LEFT JOIN sale_order_line sol ON sol.order_id = so.id
											WHERE so.state = 'done'
											AND so.invoice_status = 'invoiced'
											-- AND so.company_id = 1
											AND so.date_order::DATE = %s
											"""+m_partner+"""
											--"""+m_comp+"""
											GROUP BY so.id,ru.login
											ORDER BY ru.login
											) SELECT * FROM qry
											"""
											cm= self.env.cr
											cm.execute(qri,(linez['days'],))
											resultm= cm.dictfetchall()
											for linej in resultm:
												# print("resulty",liney)
												vals = {
													'id': 'so_%s_%s_%s_%s_%s' % (linej['so_id'],linez['days'],liney['weekly'],linex['monthly'],linex['us_id']),
													'name': '\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+'\u2005\u2007'+str(linej['name_so']),
													'level': 6,
													'columns': [{},{'name':self.format_value(linej['total'])}],
													'trust': 'normal',
													# 'unfoldable': True,
													# 'unfolded': ,
													'parent_id': 'day_%s_%s_%s_%s' % (linez['days'],liney['weekly'],linex['monthly'],linex['us_id'])
												}
												lines.append(vals)


			return lines


class inheritsteam(models.Model):
	_inherit = 'crm.team'

	members = fields.Many2many('res.users',string='Members')
	analytic = fields.Boolean(string='Use analytic')
	analytic_ac_id = fields.Many2many('account.analytic.account',string='Analytic account')