# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json
import logging
import calendar

import logging,base64
_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
	_inherit = 'account.move'


	def recompute_case_komisi(self):
		for move in self:
			if self.type == 'out_invoice':
				for line2 in move.invoice_line_ids:
					get_komisi = self.env['nrs.komisi'].search([('nrs_no_invoice', '=', move.id), ('nrs_product_id', '=', line2.product_id.id)])
					for komisi in get_komisi:
						komisi.unlink()
						
				create_res = self.create_case_komisi(move)
				if not create_res:
					continue
			elif self.type == 'out_refund':
				if move.reversed_entry_id:
					for line in move.invoice_line_ids:
						get_komisi = self.env['nrs.komisi'].search([('nrs_no_invoice', '=', self.reversed_entry_id.id), ('nrs_product_id', '=', line.product_id.id)])
						for komisi in get_komisi:
							komisi.unlink()


	def create_case_komisi(self, move):
		print("jalan----------------------")
		used_line_ids = []
		if move.invoice_payment_state == 'paid':
			payment_date = move.invoice_payments_widget.split('"date": "')[-1].split('",',1)[0]
			if payment_date and payment_date != 'false':
				move.nrs_payment_date = payment_date
			else:
				return False

			for line in move.invoice_line_ids:
				if not line.product_id:
					return False
				if line.product_id.name.lower() == 'down payment' or 'down payment' in line.name.lower():
					return False
				if line.product_id.type != 'product':
					return False

				hpp = 0
				penjualan = 0
				hpp_id = False
				potongan_id = False
				penjualan_id = False
				for item in move.line_ids:
					if item.id in used_line_ids:
						continue
					if (item.account_id != False) and (item.product_id.id == line.product_id.id):
						if 'harga pokok penjualan' in item.account_id.name.lower() and hpp_id == False:
							hpp += item.debit
							hpp_id = item.id
						elif 'potongan penjualan' in item.account_id.name.lower() and potongan_id == False:
							penjualan -= item.debit
							potongan_id = item.id
						elif 'penjualan' in item.account_id.name.lower() and penjualan_id == False:
							penjualan += item.credit
							penjualan_id = item.id
				used_line_ids.extend([hpp_id, potongan_id, penjualan_id])

				logging.info("<<<<<<hpp " + str(hpp))
				# perubahan disini karena tidak jalan ke line slanjutnya
				if hpp <= 0:
					continue
					# return False

				komisi = 0
				if line.product_id.nrs_product_mesin:
					keuntungan = round(((penjualan - hpp) / hpp) * 100)
					if keuntungan >= 10:
						komisi = (penjualan * 1) / 100
					else:
						komisi = (penjualan * 0.5) / 100
				else:
					if abs((move.nrs_payment_date - move.invoice_date).days) <= 90:
						keuntungan = round(((penjualan - hpp) / hpp) * 100)
						if keuntungan >= 10:
							komisi = (penjualan * 1) / 100
						else:
							komisi = (penjualan * 0.5) / 100
					if abs((move.nrs_payment_date - move.invoice_date).days) > 90 and move.invoice_payment_term_id.line_ids.filtered(lambda x:x.value=='balance').days > 90:
						keuntungan = round(((penjualan - hpp) / hpp) * 100)
						if keuntungan >= 10:
							komisi = (penjualan * 1) / 100
						else:
							komisi = (penjualan * 0.5) / 100

				if komisi > 0:
					if line.product_id.nrs_product_mesin:
						if abs((move.nrs_payment_date - move.invoice_date).days) <= 90:
							periode_month = move.invoice_date.month + 3
							periode_year = move.nrs_payment_date.year
						else:
							periode_month = move.nrs_payment_date.month + 1
							periode_year = move.nrs_payment_date.year

						if periode_month > 12:
							periode_month -= 12
							periode_year += 1
					else:
						periode_month = move.invoice_date.month + 3
						periode_year = move.invoice_date.year
						if periode_month > 12:
							periode_month -= 12
							periode_year += 1

					asd = self.env['nrs.komisi'].create({
								'nrs_salesperson': move.invoice_user_id.id,
								'nrs_invoice_date': move.invoice_date,
								'nrs_payment_date': move.nrs_payment_date,
								'nrs_periode': "1 - " + str(calendar.monthrange(periode_year, periode_month)[1]) + " " + str(calendar.month_name[periode_month]) + " " + str(periode_year),
								'nrs_customer': move.partner_id.id,
								'nrs_no_invoice': move.id,
								'nrs_product_id': line.product_id.id,
								'nrs_nilai_penjualan': penjualan,
								'nrs_hpp': hpp,
								'nrs_nilai_komisi': komisi,
								'nrs_usia_komisi': abs((move.nrs_payment_date - move.invoice_date).days),
								'nrs_status': 'ready',
								'company_id': move.company_id.id,
							})

		return True