# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import tools
from odoo import fields, models


class KmsReport(models.Model):
    _name = "kms.report"
    _description = "Komisi Report"
    _auto = False

    nrs_salesperson = fields.Many2one('res.users',string='Sales Person')
    nrs_invoice_date = fields.Date(string='Invoice Date')
    nrs_payment_date = fields.Date(string='Payment Date')
    nrs_periode = fields.Char(string='Periode')
    nrs_customer = fields.Many2one('res.partner', string='Customer')
    nrs_no_invoice = fields.Many2one('account.move', string='No. Invoice')
    nrs_product_id = fields.Many2one('product.product', string='Produk')
    nrs_nilai_penjualan = fields.Monetary(string='Nilai Penjualan', default=0)
    nrs_hpp = fields.Monetary(string='HPP', default=0)
    nrs_nilai_komisi = fields.Monetary(string='Nilai Komisi', default=0)
    nrs_usia_komisi = fields.Integer(string='Usia Komisi (Days)')
    nrs_status = fields.Selection([('ready','Ready'),('done','Done')], string='Status', default='ready')
    company_id = fields.Many2one('res.company', store=True, copy=False, string="Company", default=lambda self: self.env.user.company_id.id)
    currency_id = fields.Many2one('res.currency', string="Currency", related='company_id.currency_id', default=lambda self: self.env.user.company_id.currency_id.id)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        # We dont take ressource into account as we would need to move
        # the generate_series() in the FROM and use a condition on the
        # join to exclude holidays like it's done in timesheet.
        self.env.cr.execute("""
            CREATE or REPLACE VIEW %s as (
                (
                    SELECT
                    	row_number() OVER() AS id,
                        nrs_salesperson,
                        nrs_invoice_date,
                        nrs_payment_date,
                        nrs_periode,
                        nrs_customer,
                        nrs_no_invoice,
                        nrs_product_id,
                        nrs_nilai_penjualan,
                        nrs_hpp,
                        nrs_nilai_komisi,
                        nrs_usia_komisi,
                        nrs_status,
                        company_id
                    FROM
                        nrs_komisi
                )
            )
        """ % (self._table,))
